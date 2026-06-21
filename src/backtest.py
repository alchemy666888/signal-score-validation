"""Phase 3 statistics and Phase 4 account simulation."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple, Union

import numpy as np
import pandas as pd


ZONE_ORDER = ("ENTER", "PREPARE", "NO_TRADE")
TRADED_ZONES = ("ENTER", "PREPARE")


def calculate_sharpe_ratio(
    returns: Iterable[float],
    risk_free_rate: float = 0.04,
    periods_per_year: int = 2190,
) -> float:
    """Calculate annualized Sharpe from 4-hour simple returns."""
    series = pd.Series(returns, dtype=float).replace([np.inf, -np.inf], np.nan).dropna()
    if len(series) < 2:
        return 0.0
    standard_deviation = float(series.std(ddof=1))
    if standard_deviation == 0 or not math.isfinite(standard_deviation):
        return 0.0
    risk_free_per_period = (1 + float(risk_free_rate)) ** (1 / periods_per_year) - 1
    return float(
        ((series.mean() - risk_free_per_period) / standard_deviation)
        * math.sqrt(periods_per_year)
    )


def _performance_metrics(
    returns: Iterable[float],
    risk_free_rate: float = 0.04,
    periods_per_year: int = 2190,
) -> Dict[str, Any]:
    series = pd.Series(returns, dtype=float).replace([np.inf, -np.inf], np.nan).dropna()
    wins = series[series > 0]
    losses = series[series < 0]
    total = int(len(series))
    profitable = int(len(wins))
    gross_profit = float(wins.sum())
    gross_loss = float(abs(losses.sum()))
    if gross_loss > 0:
        profit_factor = gross_profit / gross_loss
    elif gross_profit > 0:
        profit_factor = float("inf")
    else:
        profit_factor = 0.0
    return {
        "total_signals": total,
        "profitable_signals": profitable,
        "losing_signals": int(total - profitable),
        "win_rate": float(profitable / total) if total else 0.0,
        "avg_return": float(series.mean()) if total else 0.0,
        "avg_win": float(wins.mean()) if len(wins) else 0.0,
        "avg_loss": float(losses.mean()) if len(losses) else 0.0,
        "gross_profit": gross_profit,
        "gross_loss": gross_loss,
        "profit_factor": float(profit_factor),
        "sharpe_ratio": calculate_sharpe_ratio(
            series,
            risk_free_rate=risk_free_rate,
            periods_per_year=periods_per_year,
        ),
    }


def analyze_by_zone(
    df: pd.DataFrame,
    return_column: str = "next_4h_return",
    risk_free_rate: float = 0.04,
    periods_per_year: int = 2190,
) -> Dict[str, Dict[str, Any]]:
    """Calculate win rate and return metrics for every signal zone."""
    if "zone" not in df or return_column not in df:
        raise ValueError(f"Data must contain zone and {return_column}")
    return {
        zone: _performance_metrics(
            df.loc[df["zone"] == zone, return_column],
            risk_free_rate,
            periods_per_year,
        )
        for zone in ZONE_ORDER
    }


def analyze_by_asset(
    df: pd.DataFrame,
    return_column: str = "next_4h_return",
    risk_free_rate: float = 0.04,
    periods_per_year: int = 2190,
) -> Dict[str, Dict[str, Any]]:
    """Calculate overall and per-zone consistency metrics by asset."""
    if "asset" not in df:
        raise ValueError("Data must contain an asset column")
    output: Dict[str, Dict[str, Any]] = {}
    for asset, group in df.groupby("asset", sort=True):
        overall = _performance_metrics(group[return_column], risk_free_rate, periods_per_year)
        zones = analyze_by_zone(group, return_column, risk_free_rate, periods_per_year)
        output[str(asset)] = {
            **overall,
            "enter_signals": zones["ENTER"]["total_signals"],
            "enter_win_rate": zones["ENTER"]["win_rate"],
            "prepare_signals": zones["PREPARE"]["total_signals"],
            "prepare_win_rate": zones["PREPARE"]["win_rate"],
            "no_trade_signals": zones["NO_TRADE"]["total_signals"],
            "no_trade_win_rate": zones["NO_TRADE"]["win_rate"],
        }
    return output


def analyze_by_month(
    df: pd.DataFrame,
    return_column: str = "next_4h_return",
    risk_free_rate: float = 0.04,
    periods_per_year: int = 2190,
) -> Dict[str, Dict[str, Any]]:
    """Calculate overall and per-zone metrics by calendar month."""
    if "timestamp" not in df:
        raise ValueError("Data must contain a timestamp column")
    data = df.copy()
    data["timestamp"] = pd.to_datetime(data["timestamp"], errors="raise")
    data["month"] = data["timestamp"].dt.to_period("M").astype(str)
    output: Dict[str, Dict[str, Any]] = {}
    for month, group in data.groupby("month", sort=True):
        overall = _performance_metrics(group[return_column], risk_free_rate, periods_per_year)
        zones = analyze_by_zone(group, return_column, risk_free_rate, periods_per_year)
        output[str(month)] = {
            **overall,
            "enter_signals": zones["ENTER"]["total_signals"],
            "enter_win_rate": zones["ENTER"]["win_rate"],
            "prepare_signals": zones["PREPARE"]["total_signals"],
            "prepare_win_rate": zones["PREPARE"]["win_rate"],
            "no_trade_signals": zones["NO_TRADE"]["total_signals"],
            "no_trade_win_rate": zones["NO_TRADE"]["win_rate"],
        }
    return output


def generate_statistics_summary(
    dfs_dict: Mapping[str, pd.DataFrame],
    config: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Aggregate all processed assets into a report-friendly statistics object."""
    if not dfs_dict:
        raise ValueError("At least one processed asset is required")
    frames: List[pd.DataFrame] = []
    for asset, frame in dfs_dict.items():
        data = frame.copy()
        if "asset" not in data:
            data["asset"] = asset
        frames.append(data)
    combined = pd.concat(frames, ignore_index=True)
    combined["timestamp"] = pd.to_datetime(combined["timestamp"], errors="raise")
    combined.sort_values(["timestamp", "asset"], inplace=True)

    params = dict((config or {}).get("backtest_params", {}))
    risk_free_rate = float(params.get("risk_free_rate_annual", 0.04))
    periods_per_year = int(params.get("periods_per_year", 2190))
    traded = combined[combined["zone"].isin(TRADED_ZONES)]
    return {
        "metadata": {
            "assets_analyzed": int(combined["asset"].nunique()),
            "asset_names": sorted(combined["asset"].astype(str).unique().tolist()),
            "total_candles": int(len(combined)),
            "start_date": combined["timestamp"].min(),
            "end_date": combined["timestamp"].max(),
        },
        "zone": analyze_by_zone(
            combined,
            risk_free_rate=risk_free_rate,
            periods_per_year=periods_per_year,
        ),
        "overall": _performance_metrics(
            combined["next_4h_return"], risk_free_rate, periods_per_year
        ),
        "traded": _performance_metrics(
            traded["next_4h_return"], risk_free_rate, periods_per_year
        ),
        "by_asset": analyze_by_asset(
            combined,
            risk_free_rate=risk_free_rate,
            periods_per_year=periods_per_year,
        ),
        "by_month": analyze_by_month(
            combined,
            risk_free_rate=risk_free_rate,
            periods_per_year=periods_per_year,
        ),
    }


def validate_results(
    stats: Mapping[str, Any],
    validation_config: Optional[Mapping[str, Any]] = None,
    drawdown_metrics: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Dict[str, Any]]:
    """Evaluate statistical and optional drawdown acceptance criteria."""
    config = dict(validation_config or {})
    minimum_group_signals = int(config.get("minimum_group_signals", 20))
    required_assets = int(config.get("consistent_assets_required", 8))
    required_months = int(config.get("consistent_months_required", 8))
    enter_rate = float(stats["zone"]["ENTER"]["win_rate"])
    prepare_rate = float(stats["zone"]["PREPARE"]["win_rate"])
    no_trade_rate = float(stats["zone"]["NO_TRADE"]["win_rate"])
    profit_factor = float(stats["traded"]["profit_factor"])
    sharpe = float(stats["traded"]["sharpe_ratio"])

    consistent_assets = sum(
        1
        for values in stats["by_asset"].values()
        if int(values["enter_signals"]) >= minimum_group_signals
        and float(values["enter_win_rate"]) > 0.55
    )
    consistent_months = sum(
        1
        for values in stats["by_month"].values()
        if int(values["enter_signals"]) >= minimum_group_signals
        and float(values["enter_win_rate"]) > 0.55
    )
    results: Dict[str, Dict[str, Any]] = {
        "enter_win_rate": {
            "label": "ENTER win rate",
            "passed": enter_rate > 0.60,
            "actual": enter_rate,
            "threshold": "> 60%",
        },
        "prepare_win_rate": {
            "label": "PREPARE win rate",
            "passed": 0.55 <= prepare_rate < 0.60,
            "actual": prepare_rate,
            "threshold": "55% to <60%",
        },
        "no_trade_win_rate": {
            "label": "NO_TRADE win rate",
            "passed": abs(no_trade_rate - 0.50) <= 0.05,
            "actual": no_trade_rate,
            "threshold": "45% to 55%",
        },
        "profit_factor": {
            "label": "Tradable-zone profit factor",
            "passed": profit_factor > 1.5,
            "actual": profit_factor,
            "threshold": "> 1.5",
        },
        "sharpe_ratio": {
            "label": "Tradable-zone Sharpe ratio",
            "passed": sharpe > 0.5,
            "actual": sharpe,
            "threshold": "> 0.5",
        },
        "asset_consistency": {
            "label": "Consistent assets",
            "passed": consistent_assets >= required_assets,
            "actual": consistent_assets,
            "threshold": f">= {required_assets}",
        },
        "month_consistency": {
            "label": "Consistent months",
            "passed": consistent_months >= required_months,
            "actual": consistent_months,
            "threshold": f">= {required_months}",
        },
    }
    if drawdown_metrics is not None:
        max_drawdown = float(drawdown_metrics["max_drawdown_pct"])
        streak = int(drawdown_metrics["longest_losing_streak"])
        recovery_trades = drawdown_metrics["recovery_trades"]
        ending_balance = float(drawdown_metrics["ending_balance"])
        starting_capital = float(drawdown_metrics["starting_capital"])
        results.update(
            {
                "max_drawdown": {
                    "label": "Maximum drawdown",
                    "passed": max_drawdown < 0.20,
                    "actual": max_drawdown,
                    "threshold": "< 20%",
                },
                "losing_streak": {
                    "label": "Longest losing streak",
                    "passed": streak < 6,
                    "actual": streak,
                    "threshold": "< 6 trades",
                },
                "recovery_trades": {
                    "label": "Recovery after max drawdown",
                    "passed": recovery_trades is not None and int(recovery_trades) < 20,
                    "actual": recovery_trades if recovery_trades is not None else "not recovered",
                    "threshold": "< 20 trades",
                },
                "equity_trend": {
                    "label": "Equity curve direction",
                    "passed": ending_balance > starting_capital,
                    "actual": ending_balance - starting_capital,
                    "threshold": "> $0 net P&L",
                },
            }
        )
    return results


def generate_validation_report(
    validation_results: Mapping[str, Mapping[str, Any]],
    *,
    print_report: bool = True,
) -> str:
    """Format validation checks as a readable checklist."""
    lines = ["VALIDATION CHECKLIST"]
    for result in validation_results.values():
        mark = "PASS" if result["passed"] else "FAIL"
        actual = result["actual"]
        if isinstance(actual, float) and math.isfinite(actual):
            actual_text = f"{actual:.4f}"
        else:
            actual_text = str(actual)
        lines.append(
            f"[{mark}] {result['label']}: {actual_text} (target {result['threshold']})"
        )
    overall = all(bool(result["passed"]) for result in validation_results.values())
    lines.append(f"FINAL VERDICT: {'PASS' if overall else 'FAIL'}")
    report = "\n".join(lines)
    if print_report:
        print(report)
    return report


@dataclass
class BacktestAccount:
    """A fixed-notional, next-candle account simulator."""

    starting_capital: float = 2000.0
    risk_per_trade: float = 50.0
    balance: float = field(init=False)
    peak_balance: float = field(init=False)
    peak_date: Optional[pd.Timestamp] = field(default=None, init=False)
    trades: List[Dict[str, Any]] = field(default_factory=list, init=False)
    drawdowns: List[Dict[str, Any]] = field(default_factory=list, init=False)
    equity_history: List[Dict[str, Any]] = field(default_factory=list, init=False)

    def __post_init__(self) -> None:
        if self.starting_capital <= 0 or self.risk_per_trade <= 0:
            raise ValueError("Capital and risk per trade must be positive")
        self.balance = float(self.starting_capital)
        self.peak_balance = float(self.starting_capital)

    def enter_trade(
        self,
        date: Any,
        asset: str,
        signal_score: float,
        entry_price: float,
        zone: str = "ENTER",
        planned_exit_date: Optional[Any] = None,
        planned_exit_price: Optional[float] = None,
    ) -> int:
        """Open a position and return its trade-list index."""
        trade = {
            "trade_id": len(self.trades) + 1,
            "entry_date": pd.Timestamp(date),
            "asset": str(asset),
            "signal_score": float(signal_score),
            "zone": str(zone),
            "entry_price": float(entry_price),
            "risk_dollars": float(self.risk_per_trade),
            "planned_exit_date": (
                pd.Timestamp(planned_exit_date) if planned_exit_date is not None else None
            ),
            "planned_exit_price": (
                float(planned_exit_price) if planned_exit_price is not None else None
            ),
            "status": "OPEN",
        }
        self.trades.append(trade)
        return len(self.trades) - 1

    def exit_trade(self, trade_idx: int, exit_date: Any, exit_price: float) -> Dict[str, Any]:
        """Close a position, calculate P&L, and update equity/drawdown state."""
        trade = self.trades[trade_idx]
        if trade["status"] != "OPEN":
            raise ValueError(f"Trade {trade_idx} is already closed")
        entry_price = float(trade["entry_price"])
        realized_return = (float(exit_price) / entry_price) - 1
        pnl = realized_return * float(trade["risk_dollars"])
        self.balance += pnl
        exit_timestamp = pd.Timestamp(exit_date)
        trade.update(
            {
                "exit_date": exit_timestamp,
                "exit_price": float(exit_price),
                "holding_hours": (
                    exit_timestamp - pd.Timestamp(trade["entry_date"])
                ).total_seconds()
                / 3600,
                "pnl_dollars": float(pnl),
                "pnl_pct": float(realized_return),
                "cumulative_balance": float(self.balance),
                "status": "CLOSED",
            }
        )
        if self.balance > self.peak_balance:
            self.peak_balance = float(self.balance)
            self.peak_date = exit_timestamp
        drawdown = (
            (self.peak_balance - self.balance) / self.peak_balance
            if self.peak_balance
            else 0.0
        )
        equity_point = {
            "date": exit_timestamp,
            "balance": float(self.balance),
            "peak_balance": float(self.peak_balance),
            "drawdown_pct": float(drawdown),
            "trade_id": int(trade["trade_id"]),
        }
        self.equity_history.append(equity_point)
        self.drawdowns.append(equity_point.copy())
        return trade

    @property
    def closed_trades(self) -> List[Dict[str, Any]]:
        return [trade for trade in self.trades if trade["status"] == "CLOSED"]

    def get_max_drawdown(self) -> Tuple[float, Optional[pd.Timestamp]]:
        if not self.drawdowns:
            return 0.0, None
        point = max(self.drawdowns, key=lambda item: item["drawdown_pct"])
        return float(point["drawdown_pct"]), pd.Timestamp(point["date"])

    def get_longest_losing_streak(self) -> int:
        longest = 0
        current = 0
        for trade in self.closed_trades:
            if float(trade["pnl_dollars"]) < 0:
                current += 1
                longest = max(longest, current)
            else:
                current = 0
        return longest


def run_backtest(
    dfs_dict: Mapping[str, pd.DataFrame],
    config: Optional[Mapping[str, Any]] = None,
    *,
    delisted_assets: Optional[Mapping[str, Mapping[str, Any]]] = None,
) -> BacktestAccount:
    """Run a chronological, max-position-limited next-candle simulation.

    When delisting metadata is supplied, no position may open on or after its
    delisting timestamp and a position spanning that timestamp is force-closed
    at the configured delisting price.
    """
    params = dict(config or {})
    starting_capital = float(params.get("starting_capital", 2000))
    risk_per_trade = float(params.get("risk_per_trade", 50))
    max_positions = int(params.get("max_positions", 4))
    if max_positions <= 0:
        raise ValueError("max_positions must be positive")
    normalized_delistings: Dict[str, Dict[str, Any]] = {}
    for raw_symbol, raw_info in (delisted_assets or {}).items():
        symbol = str(raw_symbol).upper()
        info = dict(raw_info)
        delisting_date = pd.Timestamp(info["delisting_date"])
        if delisting_date.tzinfo is not None:
            delisting_date = delisting_date.tz_convert("UTC").tz_localize(None)
        normalized_delistings[symbol] = {
            **info,
            "delisting_date": delisting_date,
            "delisting_price": float(info["delisting_price"]),
        }

    candidates: List[pd.DataFrame] = []
    for asset, frame in dfs_dict.items():
        required = {
            "timestamp",
            "close",
            "next_4h_price",
            "signal_score",
            "zone",
        }
        missing = required - set(frame.columns)
        if missing:
            raise ValueError(f"{asset} is missing backtest columns: {sorted(missing)}")
        data = frame.loc[frame["zone"].isin(TRADED_ZONES)].copy()
        data["asset"] = asset
        data["timestamp"] = pd.to_datetime(data["timestamp"], errors="raise")
        data["exit_date"] = data["timestamp"] + pd.Timedelta(hours=4)
        candidates.append(data)

    account = BacktestAccount(starting_capital, risk_per_trade)
    if not candidates:
        return account
    signals = pd.concat(candidates, ignore_index=True)
    signals.sort_values(
        ["timestamp", "signal_score", "asset"],
        ascending=[True, False, True],
        inplace=True,
    )
    open_indices: List[int] = []

    for timestamp, group in signals.groupby("timestamp", sort=True):
        still_open: List[int] = []
        for trade_idx in open_indices:
            trade = account.trades[trade_idx]
            if pd.Timestamp(trade["planned_exit_date"]) <= pd.Timestamp(timestamp):
                account.exit_trade(
                    trade_idx,
                    trade["planned_exit_date"],
                    trade["planned_exit_price"],
                )
            else:
                still_open.append(trade_idx)
        open_indices = still_open
        open_assets = {account.trades[index]["asset"] for index in open_indices}

        for row in group.itertuples(index=False):
            if account.balance <= 0 or len(open_indices) >= max_positions:
                break
            if str(row.asset) in open_assets:
                continue
            delisting = normalized_delistings.get(str(row.asset).upper())
            entry_date = pd.Timestamp(row.timestamp)
            planned_exit_date = pd.Timestamp(row.exit_date)
            planned_exit_price = float(row.next_4h_price)
            forced_delisting = False
            if delisting is not None:
                delisting_date = pd.Timestamp(delisting["delisting_date"])
                if entry_date >= delisting_date:
                    continue
                if entry_date < delisting_date <= planned_exit_date:
                    planned_exit_date = delisting_date
                    planned_exit_price = float(delisting["delisting_price"])
                    forced_delisting = True
            trade_idx = account.enter_trade(
                entry_date,
                row.asset,
                row.signal_score,
                row.close,
                row.zone,
                planned_exit_date,
                planned_exit_price,
            )
            if forced_delisting:
                account.trades[trade_idx]["forced_exit"] = True
                account.trades[trade_idx]["exit_reason"] = "delisting"
            open_indices.append(trade_idx)
            open_assets.add(str(row.asset))

    for trade_idx in open_indices:
        trade = account.trades[trade_idx]
        account.exit_trade(
            trade_idx,
            trade["planned_exit_date"],
            trade["planned_exit_price"],
        )
    return account


def _maximum_losing_run_dollars(trades: List[Dict[str, Any]]) -> float:
    largest = 0.0
    current = 0.0
    for trade in trades:
        pnl = float(trade["pnl_dollars"])
        if pnl < 0:
            current += abs(pnl)
            largest = max(largest, current)
        else:
            current = 0.0
    return largest


def calculate_drawdown_metrics(account: BacktestAccount) -> Dict[str, Any]:
    """Return drawdown, recovery, streak, and account outcome metrics."""
    trades = account.closed_trades
    max_drawdown, max_date = account.get_max_drawdown()
    recovery_trades: Optional[int] = 0
    recovery_days: Optional[float] = 0.0
    if max_date is not None and max_drawdown > 0:
        max_index = next(
            index
            for index, point in enumerate(account.equity_history)
            if pd.Timestamp(point["date"]) == max_date
            and np.isclose(float(point["drawdown_pct"]), max_drawdown)
        )
        target_peak = float(account.equity_history[max_index]["peak_balance"])
        recovery_index = next(
            (
                index
                for index in range(max_index + 1, len(account.equity_history))
                if float(account.equity_history[index]["balance"]) >= target_peak
            ),
            None,
        )
        if recovery_index is None:
            recovery_trades = None
            recovery_days = None
        else:
            recovery_trades = recovery_index - max_index
            recovery_days = (
                pd.Timestamp(account.equity_history[recovery_index]["date"]) - max_date
            ).total_seconds() / 86400

    wins = sum(float(trade["pnl_dollars"]) > 0 for trade in trades)
    losses = sum(float(trade["pnl_dollars"]) < 0 for trade in trades)
    net_pnl = float(account.balance - account.starting_capital)
    return {
        "starting_capital": float(account.starting_capital),
        "ending_balance": float(account.balance),
        "net_pnl": net_pnl,
        "return_pct": net_pnl / account.starting_capital,
        "max_drawdown_pct": float(max_drawdown),
        "max_drawdown_dollars": float(max_drawdown * account.peak_balance),
        "max_drawdown_date": max_date,
        "recovery_trades": recovery_trades,
        "recovery_days": recovery_days,
        "longest_losing_streak": account.get_longest_losing_streak(),
        "max_consecutive_loss_dollars": _maximum_losing_run_dollars(trades),
        "total_trades": len(trades),
        "winning_trades": int(wins),
        "losing_trades": int(losses),
        "win_rate": float(wins / len(trades)) if trades else 0.0,
    }


def aggregate_trade_pnl(
    account: BacktestAccount,
    frequency: Any,
) -> pd.Series:
    """Aggregate realized P&L by pandas frequency (D, W, or M)."""
    if not account.closed_trades:
        return pd.Series(dtype=float)
    frame = pd.DataFrame(account.closed_trades)
    frame["exit_date"] = pd.to_datetime(frame["exit_date"])
    normalized_frequency = (
        pd.offsets.MonthEnd() if str(frequency).upper() in {"M", "ME"} else frequency
    )
    return (
        frame.set_index("exit_date")["pnl_dollars"]
        .resample(normalized_frequency)
        .sum()
    )


def generate_trade_log(
    account: BacktestAccount,
    output_file: Union[str, Path] = "reports/backtest_trades.csv",
) -> Path:
    """Export all closed trades with account equity after each exit."""
    path = Path(output_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = [
        "trade_id",
        "entry_date",
        "asset",
        "signal_score",
        "zone",
        "entry_price",
        "exit_date",
        "exit_price",
        "holding_hours",
        "risk_dollars",
        "pnl_dollars",
        "pnl_pct",
        "cumulative_balance",
    ]
    frame = pd.DataFrame(account.closed_trades)
    if frame.empty:
        frame = pd.DataFrame(columns=columns)
    else:
        frame = frame.loc[:, columns]
    frame.to_csv(path, index=False, date_format="%Y-%m-%d %H:%M:%S")
    return path
