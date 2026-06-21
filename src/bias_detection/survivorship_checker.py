"""Track delisted assets and quantify survivorship bias."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Union

import numpy as np
import pandas as pd


PathLike = Union[str, Path]
DelistedAssets = Dict[str, Dict[str, Any]]


def _as_utc_naive(value: Any, label: str) -> pd.Timestamp:
    try:
        timestamp = pd.Timestamp(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} is not a valid timestamp: {value!r}") from exc
    if pd.isna(timestamp):
        raise ValueError(f"{label} cannot be NaT")
    if timestamp.tzinfo is not None:
        timestamp = timestamp.tz_convert("UTC").tz_localize(None)
    return timestamp


def load_delisted_assets(config_file: PathLike) -> DelistedAssets:
    """Load and validate delisting history keyed by uppercase symbol."""
    path = Path(config_file)
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict) or not isinstance(
        payload.get("delisted_history"), list
    ):
        raise ValueError("Delisted asset config requires a delisted_history list")

    assets: DelistedAssets = {}
    for index, raw_item in enumerate(payload["delisted_history"]):
        if not isinstance(raw_item, Mapping):
            raise ValueError(f"Delisted asset entry {index} must be an object")
        item = dict(raw_item)
        required = {"symbol", "delisting_date", "delisting_price"}
        missing = required - set(item)
        if missing:
            raise ValueError(
                f"Delisted asset entry {index} is missing {sorted(missing)}"
            )
        symbol = str(item["symbol"]).strip().upper()
        if not symbol:
            raise ValueError(f"Delisted asset entry {index} has an empty symbol")
        if symbol in assets:
            raise ValueError(f"Duplicate delisted asset symbol: {symbol}")
        delisting_date = _as_utc_naive(
            item["delisting_date"], f"{symbol} delisting_date"
        )
        delisting_price = float(item["delisting_price"])
        if not np.isfinite(delisting_price) or delisting_price < 0:
            raise ValueError(f"{symbol} delisting_price must be finite and non-negative")
        included = item.get(
            "included_in_backtest",
            item.get("backtest_period_included", False),
        )
        assets[symbol] = {
            **item,
            "symbol": symbol,
            "delisting_date": delisting_date,
            "delisting_price": delisting_price,
            "reason": str(item.get("reason", item.get("loss_reason", "unknown"))),
            "included_in_backtest": bool(included),
        }
    return assets


def mark_delisting(
    asset: str,
    delisting_date: Any,
    delisting_price: float,
    entry_price: float,
) -> Dict[str, Any]:
    """Describe a forced long-position close at the delisting price."""
    normalized_asset = str(asset).strip().upper()
    if not normalized_asset:
        raise ValueError("asset cannot be empty")
    entry = float(entry_price)
    exit_price = float(delisting_price)
    if not np.isfinite(entry) or entry <= 0:
        raise ValueError("entry_price must be finite and positive")
    if not np.isfinite(exit_price) or exit_price < 0:
        raise ValueError("delisting_price must be finite and non-negative")
    realized_return = (exit_price / entry) - 1
    return {
        "asset": normalized_asset,
        "exit_date": _as_utc_naive(delisting_date, "delisting_date"),
        "exit_price": exit_price,
        "entry_price": entry,
        "pnl_pct": float(realized_return),
        "forced_exit": True,
        "exit_reason": "delisting",
    }


def mark_delisting_impact(
    asset: str,
    delisting_date: Any,
    delisting_price: float,
    entry_price: float,
) -> Dict[str, Any]:
    """Backward-compatible name from the v2 task specification."""
    return mark_delisting(asset, delisting_date, delisting_price, entry_price)


def force_close_delisted_positions(
    trades_df: pd.DataFrame,
    delisted_assets: Mapping[str, Mapping[str, Any]],
) -> pd.DataFrame:
    """Force open positions to exit when their asset delists.

    Expected columns are ``asset``, ``entry_date``, ``entry_price`` and,
    optionally, ``exit_date``/``exit_price``. The input frame is not mutated.
    """
    required = {"asset", "entry_date", "entry_price"}
    missing = required - set(trades_df.columns)
    if missing:
        raise ValueError(f"Trades are missing required columns: {sorted(missing)}")
    result = trades_df.copy()
    result["asset"] = result["asset"].astype(str).str.upper()
    result["entry_date"] = pd.to_datetime(result["entry_date"], errors="raise", utc=True)
    result["entry_date"] = result["entry_date"].dt.tz_localize(None)
    if "exit_date" not in result:
        result["exit_date"] = pd.NaT
    else:
        result["exit_date"] = pd.to_datetime(
            result["exit_date"], errors="coerce", utc=True
        ).dt.tz_localize(None)
    if "exit_price" not in result:
        result["exit_price"] = np.nan
    if "forced_exit" not in result:
        result["forced_exit"] = False
    if "exit_reason" not in result:
        result["exit_reason"] = ""

    for raw_symbol, raw_info in delisted_assets.items():
        symbol = str(raw_symbol).upper()
        info = dict(raw_info)
        delisting_date = _as_utc_naive(
            info["delisting_date"], f"{symbol} delisting_date"
        )
        delisting_price = float(info["delisting_price"])
        position_open = result["exit_date"].isna() | (
            result["exit_date"] >= delisting_date
        )
        mask = (
            result["asset"].eq(symbol)
            & result["entry_date"].le(delisting_date)
            & position_open
        )
        result.loc[mask, "exit_date"] = delisting_date
        result.loc[mask, "exit_price"] = delisting_price
        result.loc[mask, "forced_exit"] = True
        result.loc[mask, "exit_reason"] = "delisting"

    numeric_entry = pd.to_numeric(result["entry_price"], errors="coerce")
    numeric_exit = pd.to_numeric(result["exit_price"], errors="coerce")
    result["pnl_pct"] = (numeric_exit / numeric_entry) - 1
    if "risk_dollars" in result:
        result["pnl_dollars"] = (
            result["pnl_pct"]
            * pd.to_numeric(result["risk_dollars"], errors="coerce")
        )
    return result


def _trade_frame(trades: Union[pd.DataFrame, Iterable[Mapping[str, Any]]]) -> pd.DataFrame:
    if isinstance(trades, pd.DataFrame):
        frame = trades.copy()
    else:
        frame = pd.DataFrame(list(trades))
    if frame.empty:
        return frame
    if "asset" not in frame:
        raise ValueError("Trades require an asset column")
    frame["asset"] = frame["asset"].astype(str).str.upper()
    return frame


def _win_mask(frame: pd.DataFrame) -> pd.Series:
    for column in ("pnl_pct", "pnl_dollars", "return", "realized_return"):
        if column in frame:
            return pd.to_numeric(frame[column], errors="coerce").fillna(0).gt(0)
    if "won" in frame:
        return frame["won"].astype(bool)
    raise ValueError(
        "Trades require pnl_pct, pnl_dollars, return, realized_return, or won"
    )


def calculate_survivorship_bias_magnitude(
    trades: Union[pd.DataFrame, Iterable[Mapping[str, Any]]],
    delisted_assets: Optional[Mapping[str, Mapping[str, Any]]] = None,
) -> float:
    """Return survivor-only win rate minus all-assets win rate.

    The result is a decimal percentage-point difference: ``0.08`` means the
    survivor-only result is inflated by eight percentage points.
    """
    frame = _trade_frame(trades)
    if frame.empty:
        return 0.0
    delisted: Set[str] = {
        str(symbol).upper() for symbol in (delisted_assets or {}).keys()
    }
    wins = _win_mask(frame)
    actual_win_rate = float(wins.mean())
    survivor_mask = ~frame["asset"].isin(delisted)
    if not survivor_mask.any():
        return 0.0
    survivor_win_rate = float(wins.loc[survivor_mask].mean())
    return survivor_win_rate - actual_win_rate


def _survivorship_metrics(
    trades: Union[pd.DataFrame, Iterable[Mapping[str, Any]]],
    delisted_assets: Mapping[str, Mapping[str, Any]],
) -> Dict[str, Any]:
    frame = _trade_frame(trades)
    if frame.empty:
        return {
            "total_trades": 0,
            "survivor_trades": 0,
            "delisted_trades": 0,
            "survivor_win_rate": 0.0,
            "total_win_rate": 0.0,
            "bias_magnitude": 0.0,
            "forced_delisting_exits": 0,
        }
    delisted = {str(symbol).upper() for symbol in delisted_assets}
    wins = _win_mask(frame)
    survivor_mask = ~frame["asset"].isin(delisted)
    survivor_rate = float(wins.loc[survivor_mask].mean()) if survivor_mask.any() else 0.0
    total_rate = float(wins.mean())
    forced = (
        int(frame["forced_exit"].eq(True).sum())
        if "forced_exit" in frame
        else 0
    )
    return {
        "total_trades": int(len(frame)),
        "survivor_trades": int(survivor_mask.sum()),
        "delisted_trades": int((~survivor_mask).sum()),
        "survivor_win_rate": survivor_rate,
        "total_win_rate": total_rate,
        "bias_magnitude": survivor_rate - total_rate,
        "forced_delisting_exits": forced,
    }


def generate_survivorship_report(
    trades: Union[pd.DataFrame, Iterable[Mapping[str, Any]]],
    delisted_assets: Mapping[str, Mapping[str, Any]],
    assets_tested: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Build an explicit survivorship-bias report."""
    metrics = _survivorship_metrics(trades, delisted_assets)
    tested = {
        str(asset).upper()
        for asset in (
            assets_tested
            if assets_tested is not None
            else _trade_frame(trades).get("asset", pd.Series(dtype=str)).tolist()
        )
    }
    delisted_symbols = {str(symbol).upper() for symbol in delisted_assets}
    configured_included = {
        str(symbol).upper()
        for symbol, info in delisted_assets.items()
        if bool(info.get("included_in_backtest", False))
    }
    if tested:
        hidden = delisted_symbols - tested
    else:
        hidden = delisted_symbols - configured_included
    assets_total = len(tested)
    delisted_tested = tested & delisted_symbols
    survivors = tested - delisted_symbols
    bias = float(metrics["bias_magnitude"])

    if hidden:
        status = "FAIL"
        recommendation = (
            "Add every relevant delisted asset to the tested universe; results "
            "currently hide failed assets."
        )
    elif bias >= 0.15:
        status = "FAIL"
        recommendation = (
            f"Results are inflated by {bias:.2%}; redesign or materially lower "
            "performance expectations."
        )
    elif bias >= 0.05:
        status = "WARNING"
        recommendation = (
            f"Results are inflated by {bias:.2%}; use all-assets metrics and "
            "disclose the adjustment."
        )
    else:
        status = "PASS"
        recommendation = "Delisted assets are represented and measured bias is small."

    summary = (
        f"{status}: {assets_total} assets tested, {len(delisted_tested)} delisted, "
        f"survivorship bias {bias:+.2%}"
    )
    return {
        "check": "survivorship_bias",
        "passed": status != "FAIL",
        "status": status,
        "assets_tested": assets_total,
        "still_trading": len(survivors),
        "delisted": len(delisted_tested),
        "hidden_delisted_assets": sorted(hidden),
        **metrics,
        "significant_bias": abs(bias) >= 0.10,
        "recommendation": recommendation,
        "summary": summary,
    }


class SurvivorshipChecker:
    """Stateful delisting tracker and report generator."""

    def __init__(
        self,
        delisted_assets: Optional[Mapping[str, Mapping[str, Any]]] = None,
        *,
        config_file: Optional[PathLike] = None,
        assets_tested: Optional[Sequence[str]] = None,
        trades: Optional[Union[pd.DataFrame, Iterable[Mapping[str, Any]]]] = None,
    ) -> None:
        if delisted_assets is not None and config_file is not None:
            raise ValueError("Provide delisted_assets or config_file, not both")
        loaded = (
            load_delisted_assets(config_file)
            if config_file is not None
            else dict(delisted_assets or {})
        )
        self.delisted_assets: DelistedAssets = {
            str(symbol).upper(): deepcopy(dict(info))
            for symbol, info in loaded.items()
        }
        self.assets_tested = {
            str(asset).upper() for asset in (assets_tested or [])
        }
        self.trades = _trade_frame([] if trades is None else trades)
        self.delisting_events: List[Dict[str, Any]] = []

    def mark_delisting(
        self,
        asset: str,
        delisting_date: Any,
        delisting_price: float,
        entry_price: float,
    ) -> Dict[str, Any]:
        event = mark_delisting(
            asset, delisting_date, delisting_price, entry_price
        )
        self.delisting_events.append(event)
        return event

    def apply_to_trades(self, trades_df: pd.DataFrame) -> pd.DataFrame:
        self.trades = force_close_delisted_positions(
            trades_df, self.delisted_assets
        )
        self.assets_tested.update(self.trades["asset"].astype(str).str.upper())
        self.delisting_events = self.trades.loc[
            self.trades["forced_exit"].fillna(False).astype(bool)
        ].to_dict("records")
        return self.trades.copy()

    def calculate_survivorship_bias_magnitude(self) -> float:
        return calculate_survivorship_bias_magnitude(
            self.trades, self.delisted_assets
        )

    def generate_survivorship_report(self) -> Dict[str, Any]:
        return generate_survivorship_report(
            self.trades,
            self.delisted_assets,
            sorted(self.assets_tested) if self.assets_tested else None,
        )

    def report(self) -> Dict[str, Any]:
        return self.generate_survivorship_report()
