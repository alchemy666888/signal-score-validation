"""Market regime classification."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


REGIMES = ("TRENDING_UP", "TRENDING_DOWN", "RANGING", "VOLATILE", "MIXED")


def detect_regime(row: Any) -> str:
    """Classify a candle using EMA alignment, ADX, and Bollinger width."""
    price = float(row["close"])
    ema20 = float(row["ema20"])
    ema50 = float(row["ema50"])
    adx = float(row["adx14"])
    bb_width = float(row["bb_width"])
    if price > ema20 > ema50 and adx > 30:
        return "TRENDING_UP"
    if price < ema20 < ema50 and adx > 30:
        return "TRENDING_DOWN"
    if adx < 25 and bb_width < 0.10:
        return "RANGING"
    if adx < 30 and bb_width > 0.15:
        return "VOLATILE"
    return "MIXED"


def add_regime_to_df(df: pd.DataFrame) -> pd.DataFrame:
    """Add a vectorized ``regime`` column to a copy of the frame."""
    required = {"close", "ema20", "ema50", "adx14", "bb_width"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns for regime detection: {sorted(missing)}")
    result = df.copy()
    conditions = [
        (result["close"] > result["ema20"])
        & (result["ema20"] > result["ema50"])
        & (result["adx14"] > 30),
        (result["close"] < result["ema20"])
        & (result["ema20"] < result["ema50"])
        & (result["adx14"] > 30),
        (result["adx14"] < 25) & (result["bb_width"] < 0.10),
        (result["adx14"] < 30) & (result["bb_width"] > 0.15),
    ]
    result["regime"] = np.select(
        conditions,
        ["TRENDING_UP", "TRENDING_DOWN", "RANGING", "VOLATILE"],
        default="MIXED",
    )
    return result
