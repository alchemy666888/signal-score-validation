"""Run all four signal validation phases from one command."""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from typing import List, Optional, Sequence

from config import PROJECT_ROOT, ensure_output_directories, load_config
from src.bias_detection.look_ahead_checker import LookAheadChecker
from src.bias_detection.survivorship_checker import (
    generate_survivorship_report,
    load_delisted_assets,
)
from src.backtest import (
    aggregate_trade_pnl,
    calculate_drawdown_metrics,
    generate_statistics_summary,
    generate_trade_log,
    generate_validation_report,
    run_backtest,
    validate_results,
)
from src.fetch_data import download_all_assets
from src.indicators import calculate_all_indicators, validate_indicator_ranges
from src.regime_detector import add_regime_to_df
from src.reporter import (
    export_data_status_csv,
    export_statistics_csv,
    generate_html_report,
    plot_drawdown_chart,
    plot_equity_curve,
    plot_monthly_returns,
    write_validation_report,
)
from src.signal_score import (
    add_signal_scores_to_df,
    calculate_forward_returns,
    export_enriched_data,
)


LOGGER = logging.getLogger("signal_validator")
DIVIDER = "═" * 59


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate trading signal scores on Binance data")
    parser.add_argument(
        "--assets",
        help="Comma-separated Binance symbols; defaults to config/assets.json",
    )
    parser.add_argument("--months", type=int, help="Override configured lookback months")
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Ignore valid local cache files and re-download data",
    )
    parser.add_argument(
        "--log-level",
        default="WARNING",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
    )
    return parser


def _print_header() -> None:
    print(DIVIDER)
    print("  SIGNAL SCORE VALIDATOR v1.0")
    print(DIVIDER)


def _parse_assets(raw: Optional[str], configured: Sequence[str]) -> List[str]:
    if not raw:
        return list(configured)
    assets = [item.strip().upper() for item in raw.split(",") if item.strip()]
    if not assets:
        raise ValueError("--assets did not contain any valid symbols")
    return list(dict.fromkeys(assets))


def run_pipeline(
    *,
    assets_override: Optional[str] = None,
    months_override: Optional[int] = None,
    refresh: bool = False,
) -> int:
    """Execute data collection, signal calculation, statistics, and simulation."""
    started = time.perf_counter()
    ensure_output_directories(PROJECT_ROOT)
    config = load_config()
    asset_config = config["assets"]
    weights_config = config["weights"]
    validation_config = weights_config["validation"]
    backtest_params = weights_config["backtest_params"]
    assets = _parse_assets(assets_override, asset_config["assets"])
    delisted_assets = load_delisted_assets(
        PROJECT_ROOT / "config/delisted_assets.json"
    )
    months = int(months_override or asset_config["lookback_months"])
    if months <= 0:
        raise ValueError("Lookback months must be positive")

    _print_header()
    print("\nPHASE 1: DATA COLLECTION")
    statuses = {}
    raw_data = download_all_assets(
        assets,
        interval=asset_config["binance_interval"],
        months=months,
        cache_dir=PROJECT_ROOT / "data/cache",
        raw_dir=PROJECT_ROOT / "data/raw",
        refresh=refresh,
        minimum_candles=int(validation_config["minimum_candles"]),
        timeout=float(asset_config["request_timeout_seconds"]),
        retries=int(asset_config["request_retries"]),
        request_delay=float(asset_config["request_delay_seconds"]),
        base_urls=asset_config["binance_base_urls"],
        status_report=statuses,
    )
    export_data_status_csv(statuses, PROJECT_ROOT / "reports/data_validation.csv")
    for asset in assets:
        status = statuses.get(asset, {"status": "error", "message": "no status"})
        if status["status"] == "ok":
            print(
                f"  ✓ {asset:<12} {status['candles']:>5} candles "
                f"({status.get('source', 'api')})"
            )
        else:
            print(f"  ⚠ {asset:<12} skipped: {status.get('message', status['status'])}")
    if not raw_data:
        print("\nNo valid Binance assets were available. See reports/data_validation.csv.")
        return 1
    print(f"  ✓ Validated {len(raw_data)} of {len(assets)} configured symbols")

    print("\nPHASE 2: SIGNAL CALCULATION")
    processed = {}
    audit_path = PROJECT_ROOT / "reports/look_ahead_audit.jsonl"
    audit_path.write_text("", encoding="utf-8")
    look_ahead_checker = LookAheadChecker(audit_path)
    for asset, frame in raw_data.items():
        enriched = calculate_all_indicators(frame, drop_warmup=True)
        indicators_valid, message = validate_indicator_ranges(enriched)
        if not indicators_valid:
            statuses[asset] = {
                **statuses[asset],
                "status": "indicator_error",
                "message": message,
            }
            print(f"  ✗ {asset:<12} {message}")
            continue
        enriched = add_regime_to_df(enriched)
        enriched = add_signal_scores_to_df(enriched, weights_config)
        look_ahead_checker.audit_dataframe(
            enriched,
            asset=asset,
            timestamp_represents_open=True,
            candle_duration="4h",
        )
        enriched = calculate_forward_returns(enriched)
        enriched.insert(1, "asset", asset)
        output = export_enriched_data(
            enriched,
            asset,
            PROJECT_ROOT / "data/processed",
        )
        processed[asset] = enriched
        distribution = enriched["zone"].value_counts(normalize=True)
        print(
            f"  ✓ {asset:<12} {len(enriched):>5} scored candles · "
            f"ENTER {distribution.get('ENTER', 0):.1%}, "
            f"PREPARE {distribution.get('PREPARE', 0):.1%}"
        )
        LOGGER.info("Exported %s", output)
    export_data_status_csv(statuses, PROJECT_ROOT / "reports/data_validation.csv")
    if not processed:
        print("\nIndicator calculation failed for every asset.")
        return 1
    look_ahead_report = look_ahead_checker.report()
    (PROJECT_ROOT / "reports/look_ahead_report.json").write_text(
        json.dumps(look_ahead_report, indent=2),
        encoding="utf-8",
    )
    print(f"  {look_ahead_report['summary']}")

    print("\nPHASE 3: STATISTICAL ANALYSIS")
    stats = generate_statistics_summary(processed, weights_config)
    zone_stats = stats["zone"]
    for zone in ("ENTER", "PREPARE", "NO_TRADE"):
        values = zone_stats[zone]
        print(
            f"  {zone:<10} {values['win_rate']:>6.1%} win rate "
            f"({values['total_signals']:,} signals)"
        )
    print(f"  Profit factor: {stats['traded']['profit_factor']:.3f}")
    print(f"  Sharpe ratio:  {stats['traded']['sharpe_ratio']:.3f}")
    export_statistics_csv(stats, PROJECT_ROOT / "reports/statistics.csv")

    print("\nPHASE 4: BACKTEST SIMULATION")
    account = run_backtest(
        processed,
        backtest_params,
        delisted_assets=delisted_assets,
    )
    drawdown = calculate_drawdown_metrics(account)
    generate_trade_log(account, PROJECT_ROOT / "reports/backtest_trades.csv")
    plot_equity_curve(account, PROJECT_ROOT / "reports/equity_curve.png")
    plot_drawdown_chart(account, PROJECT_ROOT / "reports/drawdown_chart.png")
    monthly_pnl = aggregate_trade_pnl(account, "ME")
    plot_monthly_returns(monthly_pnl, PROJECT_ROOT / "reports/monthly_returns.png")
    print(
        f"  Account: ${drawdown['starting_capital']:,.2f} → "
        f"${drawdown['ending_balance']:,.2f} ({drawdown['return_pct']:+.2%})"
    )
    print(f"  Trades: {drawdown['total_trades']:,}")
    print(f"  Max drawdown: {drawdown['max_drawdown_pct']:.2%}")
    print(f"  Longest losing streak: {drawdown['longest_losing_streak']}")

    survivorship_report = generate_survivorship_report(
        account.closed_trades,
        delisted_assets,
        assets_tested=sorted(processed),
    )
    (PROJECT_ROOT / "reports/survivorship_report.json").write_text(
        json.dumps(survivorship_report, indent=2),
        encoding="utf-8",
    )
    print(f"  {survivorship_report['summary']}")

    validation = validate_results(stats, validation_config, drawdown)
    validation["look_ahead_bias"] = {
        "label": "Look-ahead bias",
        "passed": bool(look_ahead_report["passed"]),
        "actual": int(look_ahead_report["violations_found"]),
        "threshold": "0 violations",
    }
    validation["survivorship_bias"] = {
        "label": "Survivorship bias rate",
        "passed": bool(survivorship_report["passed"]),
        "actual": float(survivorship_report["bias_magnitude"]),
        "threshold": "< 15% bias and 0 hidden assets",
    }
    validation_text = generate_validation_report(validation, print_report=False)
    write_validation_report(
        validation_text,
        PROJECT_ROOT / "reports/validation_report.txt",
    )
    report_path = generate_html_report(
        stats,
        validation,
        PROJECT_ROOT / "reports/backtest_summary.html",
        drawdown_metrics=drawdown,
        data_statuses=statuses,
    )
    passed = all(result["passed"] for result in validation.values())
    elapsed = time.perf_counter() - started
    print(f"\n{DIVIDER}")
    print(f"FINAL VERDICT: {'✅ SYSTEM PASSES VALIDATION' if passed else '❌ SYSTEM FAILS VALIDATION'}")
    print(DIVIDER)
    print(f"Completed in {elapsed:.1f}s")
    print(f"Report: {report_path}")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _build_parser().parse_args(argv)
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(levelname)s %(name)s: %(message)s",
    )
    try:
        return run_pipeline(
            assets_override=args.assets,
            months_override=args.months,
            refresh=args.refresh,
        )
    except KeyboardInterrupt:
        print("\nCancelled.")
        return 130
    except Exception as exc:
        LOGGER.exception("Pipeline failed")
        print(f"\nPipeline failed: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
