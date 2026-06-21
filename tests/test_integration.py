from pathlib import Path

from config import load_weights
from src.backtest import (
    aggregate_trade_pnl,
    calculate_drawdown_metrics,
    generate_statistics_summary,
    generate_trade_log,
    run_backtest,
    validate_results,
)
from src.indicators import calculate_all_indicators
from src.regime_detector import add_regime_to_df
from src.reporter import (
    export_statistics_csv,
    generate_html_report,
    plot_drawdown_chart,
    plot_equity_curve,
    plot_monthly_returns,
)
from src.signal_score import add_signal_scores_to_df, calculate_forward_returns


def test_full_offline_pipeline(synthetic_ohlcv, tmp_path: Path):
    weights = load_weights()
    frame = calculate_all_indicators(synthetic_ohlcv, drop_warmup=True)
    frame = add_regime_to_df(frame)
    frame = add_signal_scores_to_df(frame, weights)
    frame = calculate_forward_returns(frame)
    frame.insert(1, "asset", "TESTUSDT")
    processed = {"TESTUSDT": frame}

    stats = generate_statistics_summary(processed, weights)
    account = run_backtest(processed, weights["backtest_params"])
    drawdown = calculate_drawdown_metrics(account)
    validation = validate_results(stats, weights["validation"], drawdown)

    export_statistics_csv(stats, tmp_path / "statistics.csv")
    generate_trade_log(account, tmp_path / "backtest_trades.csv")
    plot_equity_curve(account, tmp_path / "equity_curve.png")
    plot_drawdown_chart(account, tmp_path / "drawdown_chart.png")
    plot_monthly_returns(aggregate_trade_pnl(account, "M"), tmp_path / "monthly_returns.png")
    report = generate_html_report(
        stats,
        validation,
        tmp_path / "backtest_summary.html",
        drawdown_metrics=drawdown,
    )

    assert report.exists()
    assert (tmp_path / "statistics.csv").exists()
    assert (tmp_path / "backtest_trades.csv").exists()
    assert "Signal Score Validation Report" in report.read_text(encoding="utf-8")
