"""CSV, text, chart, and standalone HTML report generation."""

from __future__ import annotations

import html
import math
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Optional, Union

_cache_root = Path(tempfile.gettempdir()) / "signal-validator-cache"
_cache_root.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(_cache_root / "matplotlib"))
os.environ.setdefault("XDG_CACHE_HOME", str(_cache_root))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.backtest import BacktestAccount


def _display(value: Any, kind: str = "number") -> str:
    if value is None:
        return "N/A"
    if isinstance(value, (float, np.floating)):
        if math.isnan(float(value)):
            return "N/A"
        if math.isinf(float(value)):
            return "∞"
        if kind == "percent":
            return f"{float(value):.2%}"
        if kind == "currency":
            return f"${float(value):,.2f}"
        return f"{float(value):.3f}"
    return html.escape(str(value))


def export_statistics_csv(
    stats: Mapping[str, Any],
    output_file: Union[str, Path] = "reports/statistics.csv",
) -> Path:
    """Export zone and overall statistics in the requested wide format."""
    path = Path(output_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    zone = stats["zone"]
    metric_names = [
        "total_signals",
        "profitable_signals",
        "win_rate",
        "avg_return",
        "avg_win",
        "avg_loss",
        "profit_factor",
        "sharpe_ratio",
    ]
    rows = []
    for metric in metric_names:
        rows.append(
            {
                "metric": metric,
                "enter_zone": zone["ENTER"][metric],
                "prepare_zone": zone["PREPARE"][metric],
                "no_trade_zone": zone["NO_TRADE"][metric],
                "overall": stats["overall"][metric],
                "traded_zones": stats["traded"][metric],
            }
        )
    pd.DataFrame(rows).to_csv(path, index=False)

    per_asset_path = path.with_name("statistics_by_asset.csv")
    pd.DataFrame.from_dict(stats["by_asset"], orient="index").rename_axis("asset").to_csv(
        per_asset_path
    )
    per_month_path = path.with_name("statistics_by_month.csv")
    pd.DataFrame.from_dict(stats["by_month"], orient="index").rename_axis("month").to_csv(
        per_month_path
    )
    return path


def export_data_status_csv(
    statuses: Mapping[str, Mapping[str, Any]],
    output_file: Union[str, Path] = "reports/data_validation.csv",
) -> Path:
    """Export supported, invalid, and unsupported symbol outcomes."""
    path = Path(output_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame.from_dict(statuses, orient="index").rename_axis("asset").reset_index()
    frame.to_csv(path, index=False)
    return path


def write_validation_report(
    report: str,
    output_file: Union[str, Path] = "reports/validation_report.txt",
) -> Path:
    path = Path(output_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report + "\n", encoding="utf-8")
    return path


def _save_placeholder(path: Path, title: str, message: str) -> Path:
    figure, axis = plt.subplots(figsize=(10, 4))
    axis.axis("off")
    axis.set_title(title)
    axis.text(0.5, 0.5, message, ha="center", va="center")
    figure.tight_layout()
    figure.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(figure)
    return path


def plot_equity_curve(
    account: BacktestAccount,
    output_file: Union[str, Path] = "reports/equity_curve.png",
) -> Path:
    """Plot realized account balance through time."""
    path = Path(output_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not account.equity_history:
        return _save_placeholder(path, "Equity Curve", "No trades were generated")
    frame = pd.DataFrame(account.equity_history)
    frame["date"] = pd.to_datetime(frame["date"])
    figure, axis = plt.subplots(figsize=(11, 4.8))
    axis.plot(frame["date"], frame["balance"], color="#2563eb", linewidth=1.5)
    axis.axhline(
        account.starting_capital,
        color="#64748b",
        linestyle="--",
        linewidth=1,
        label="Starting capital",
    )
    axis.fill_between(
        frame["date"],
        account.starting_capital,
        frame["balance"],
        alpha=0.10,
        color="#2563eb",
    )
    axis.set_title("Realized Equity Curve")
    axis.set_ylabel("Account balance (USD)")
    axis.grid(alpha=0.2)
    axis.legend(loc="best")
    figure.autofmt_xdate()
    figure.tight_layout()
    figure.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(figure)
    return path


def plot_drawdown_chart(
    account: BacktestAccount,
    output_file: Union[str, Path] = "reports/drawdown_chart.png",
) -> Path:
    """Plot percentage drawdown from the running equity peak."""
    path = Path(output_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not account.drawdowns:
        return _save_placeholder(path, "Drawdown", "No drawdown observations")
    frame = pd.DataFrame(account.drawdowns)
    frame["date"] = pd.to_datetime(frame["date"])
    values = -100 * frame["drawdown_pct"].astype(float)
    figure, axis = plt.subplots(figsize=(11, 4.2))
    axis.plot(frame["date"], values, color="#dc2626", linewidth=1)
    axis.fill_between(frame["date"], 0, values, color="#ef4444", alpha=0.25)
    axis.set_title("Drawdown From Running Peak")
    axis.set_ylabel("Drawdown (%)")
    axis.grid(alpha=0.2)
    figure.autofmt_xdate()
    figure.tight_layout()
    figure.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(figure)
    return path


def plot_monthly_returns(
    monthly_stats: Any,
    output_file: Union[str, Path] = "reports/monthly_returns.png",
) -> Path:
    """Plot monthly realized P&L from a Series or month-to-value mapping."""
    path = Path(output_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(monthly_stats, pd.Series):
        series = monthly_stats.copy()
    else:
        series = pd.Series(monthly_stats, dtype=float)
    if series.empty:
        return _save_placeholder(path, "Monthly P&L", "No monthly results")
    labels = [
        value.strftime("%Y-%m") if hasattr(value, "strftime") else str(value)
        for value in series.index
    ]
    values = series.astype(float).to_numpy()
    colors = np.where(values >= 0, "#16a34a", "#dc2626")
    figure, axis = plt.subplots(figsize=(11, 4.4))
    axis.bar(labels, values, color=colors)
    axis.axhline(0, color="#334155", linewidth=0.8)
    axis.set_title("Monthly Realized P&L")
    axis.set_ylabel("P&L (USD)")
    axis.tick_params(axis="x", rotation=45)
    axis.grid(axis="y", alpha=0.2)
    figure.tight_layout()
    figure.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(figure)
    return path


def _zone_table(stats: Mapping[str, Any]) -> str:
    rows = []
    for zone in ("ENTER", "PREPARE", "NO_TRADE"):
        values = stats["zone"][zone]
        rows.append(
            "<tr>"
            f"<td><span class='zone {zone.lower()}'>{zone}</span></td>"
            f"<td>{values['total_signals']:,}</td>"
            f"<td>{_display(values['win_rate'], 'percent')}</td>"
            f"<td>{_display(values['avg_return'], 'percent')}</td>"
            f"<td>{_display(values['profit_factor'])}</td>"
            f"<td>{_display(values['sharpe_ratio'])}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _asset_table(stats: Mapping[str, Any]) -> str:
    rows = []
    for asset, values in stats["by_asset"].items():
        rows.append(
            "<tr>"
            f"<td>{html.escape(asset)}</td>"
            f"<td>{values['total_signals']:,}</td>"
            f"<td>{values['enter_signals']:,}</td>"
            f"<td>{_display(values['enter_win_rate'], 'percent')}</td>"
            f"<td>{_display(values['win_rate'], 'percent')}</td>"
            f"<td>{_display(values['profit_factor'])}</td>"
            f"<td>{_display(values['sharpe_ratio'])}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _validation_list(validation_results: Mapping[str, Mapping[str, Any]]) -> str:
    items = []
    for result in validation_results.values():
        status = "pass" if result["passed"] else "fail"
        icon = "✓" if result["passed"] else "✗"
        actual = result["actual"]
        if "rate" in result["label"].lower() or "drawdown" in result["label"].lower():
            actual_text = _display(actual, "percent") if isinstance(actual, float) else str(actual)
        else:
            actual_text = _display(actual)
        items.append(
            f"<li class='{status}'><strong>{icon} {html.escape(result['label'])}</strong>"
            f"<span>{actual_text} · target {html.escape(str(result['threshold']))}</span></li>"
        )
    return "\n".join(items)


def generate_html_report(
    stats: Mapping[str, Any],
    validation_results: Mapping[str, Mapping[str, Any]],
    output_file: Union[str, Path] = "reports/backtest_summary.html",
    *,
    drawdown_metrics: Optional[Mapping[str, Any]] = None,
    data_statuses: Optional[Mapping[str, Mapping[str, Any]]] = None,
) -> Path:
    """Generate a self-contained summary page referencing local PNG charts."""
    path = Path(output_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata = stats["metadata"]
    drawdown = dict(drawdown_metrics or {})
    passed = all(bool(item["passed"]) for item in validation_results.values())
    unsupported = [
        asset
        for asset, status in (data_statuses or {}).items()
        if status.get("status") != "ok"
    ]
    unsupported_html = (
        "<p class='warning'><strong>Skipped symbols:</strong> "
        + ", ".join(html.escape(asset) for asset in unsupported)
        + ". See data_validation.csv for details.</p>"
        if unsupported
        else ""
    )
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    start = pd.Timestamp(metadata["start_date"]).strftime("%Y-%m-%d")
    end = pd.Timestamp(metadata["end_date"]).strftime("%Y-%m-%d")
    verdict_class = "pass-card" if passed else "fail-card"
    verdict = "PASS" if passed else "FAIL"

    document = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Signal Score Validation Report</title>
<style>
:root {{ color-scheme: light; --ink:#0f172a; --muted:#64748b; --line:#e2e8f0; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:#f8fafc; color:var(--ink); font:15px/1.5 system-ui,-apple-system,sans-serif; }}
main {{ max-width:1180px; margin:0 auto; padding:32px 22px 60px; }}
h1,h2 {{ margin:0 0 12px; }} h2 {{ font-size:20px; margin-top:30px; }}
.subtitle {{ color:var(--muted); margin:0 0 24px; }}
.cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; }}
.card {{ background:white; border:1px solid var(--line); border-radius:12px; padding:16px; }}
.card span {{ display:block; color:var(--muted); font-size:12px; text-transform:uppercase; letter-spacing:.05em; }}
.card strong {{ display:block; font-size:24px; margin-top:4px; }}
.pass-card {{ border-left:6px solid #16a34a; }} .fail-card {{ border-left:6px solid #dc2626; }}
.table-wrap {{ overflow:auto; border:1px solid var(--line); border-radius:12px; background:white; }}
table {{ width:100%; border-collapse:collapse; }} th,td {{ padding:11px 13px; border-bottom:1px solid var(--line); text-align:right; white-space:nowrap; }}
th:first-child,td:first-child {{ text-align:left; }} th {{ background:#f1f5f9; font-size:12px; text-transform:uppercase; }}
.zone {{ font-weight:700; }} .enter {{ color:#15803d; }} .prepare {{ color:#b45309; }} .no_trade {{ color:#64748b; }}
.checks {{ list-style:none; padding:0; display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:10px; }}
.checks li {{ background:white; border:1px solid var(--line); border-radius:10px; padding:12px; display:flex; justify-content:space-between; gap:16px; }}
.checks li span {{ color:var(--muted); }} .checks .pass strong {{ color:#15803d; }} .checks .fail strong {{ color:#b91c1c; }}
.charts {{ display:grid; grid-template-columns:1fr; gap:16px; }} .charts img {{ width:100%; background:white; border:1px solid var(--line); border-radius:12px; }}
.warning {{ background:#fff7ed; border:1px solid #fed7aa; border-radius:10px; padding:12px; }}
.guide {{ color:#334155; background:#eef2ff; border-radius:12px; padding:16px 18px; }}
footer {{ color:var(--muted); margin-top:32px; }}
</style>
</head>
<body><main>
<h1>Signal Score Validation Report</h1>
<p class="subtitle">{start} to {end} · generated {generated}</p>
<div class="cards">
  <div class="card {verdict_class}"><span>Final verdict</span><strong>{verdict}</strong></div>
  <div class="card"><span>Assets analyzed</span><strong>{metadata['assets_analyzed']}</strong></div>
  <div class="card"><span>Scored candles</span><strong>{metadata['total_candles']:,}</strong></div>
  <div class="card"><span>Tradable win rate</span><strong>{_display(stats['traded']['win_rate'], 'percent')}</strong></div>
  <div class="card"><span>Profit factor</span><strong>{_display(stats['traded']['profit_factor'])}</strong></div>
  <div class="card"><span>Sharpe ratio</span><strong>{_display(stats['traded']['sharpe_ratio'])}</strong></div>
</div>
{unsupported_html}
<h2>Zone performance</h2>
<div class="table-wrap"><table>
<thead><tr><th>Zone</th><th>Signals</th><th>Win rate</th><th>Average return</th><th>Profit factor</th><th>Sharpe</th></tr></thead>
<tbody>{_zone_table(stats)}</tbody>
</table></div>
<h2>Account simulation</h2>
<div class="cards">
  <div class="card"><span>Ending balance</span><strong>{_display(drawdown.get('ending_balance'), 'currency')}</strong></div>
  <div class="card"><span>Net P&amp;L</span><strong>{_display(drawdown.get('net_pnl'), 'currency')}</strong></div>
  <div class="card"><span>Maximum drawdown</span><strong>{_display(drawdown.get('max_drawdown_pct'), 'percent')}</strong></div>
  <div class="card"><span>Trades</span><strong>{_display(drawdown.get('total_trades'))}</strong></div>
  <div class="card"><span>Longest losing streak</span><strong>{_display(drawdown.get('longest_losing_streak'))}</strong></div>
  <div class="card"><span>Recovery trades</span><strong>{_display(drawdown.get('recovery_trades'))}</strong></div>
</div>
<h2>Validation checklist</h2>
<ul class="checks">{_validation_list(validation_results)}</ul>
<h2>Charts</h2>
<div class="charts">
  <img src="equity_curve.png" alt="Equity curve">
  <img src="drawdown_chart.png" alt="Drawdown chart">
  <img src="monthly_returns.png" alt="Monthly realized P and L">
</div>
<h2>Per-asset performance</h2>
<div class="table-wrap"><table>
<thead><tr><th>Asset</th><th>Signals</th><th>ENTER signals</th><th>ENTER win rate</th><th>Overall win rate</th><th>Profit factor</th><th>Sharpe</th></tr></thead>
<tbody>{_asset_table(stats)}</tbody>
</table></div>
<h2>Interpretation</h2>
<div class="guide">
<p><strong>PASS</strong> means every configured statistical and drawdown checkpoint passed on this exact sample. A FAIL is useful evidence, not a software error: inspect zone and asset tables before changing weights.</p>
<p>Returns are long-only next-4-hour returns, Sharpe is annualized for six crypto candles per day, and each simulated trade applies its return to a fixed $50 notional amount. Fees and slippage are intentionally excluded by the specification.</p>
</div>
<footer>Generated by Signal Score Validator v1.0</footer>
</main></body></html>"""
    path.write_text(document, encoding="utf-8")
    return path
