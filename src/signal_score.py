"""Phase 2 composite signal scoring and forward return calculation."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Union

import numpy as np
import pandas as pd


DEFAULT_WEIGHTS = {
    "trend": 0.30,
    "momentum": 0.25,
    "volatility": 0.20,
    "volume": 0.15,
    "regime_fit": 0.10,
}
DEFAULT_THRESHOLDS = {"enter_min": 65, "prepare_min": 50, "prepare_max": 64}


def trend_component(row: Any, maximum: float = 30.0) -> float:
    """Score EMA alignment, symmetrically for uptrends and downtrends."""
    price = float(row["close"])
    ema20 = float(row["ema20"])
    ema50 = float(row["ema50"])
    if price > ema20 > ema50 or price < ema20 < ema50:
        return float(maximum)
    if not np.isclose(ema20, ema50):
        return float(maximum) * 0.5
    return 0.0


def momentum_component(row: Any, maximum: float = 25.0) -> float:
    """Award full points when healthy RSI and positive MACD agree."""
    rsi_condition = 40 <= float(row["rsi14"]) <= 70
    macd_condition = float(row["macd_hist"]) > 0
    if rsi_condition and macd_condition:
        return float(maximum)
    if rsi_condition or macd_condition:
        return float(maximum) * 0.2
    return 0.0


def volatility_component(row: Any, maximum: float = 20.0) -> float:
    """Score trend strength using ADX."""
    adx = float(row["adx14"])
    if adx > 30:
        return float(maximum)
    if adx > 20:
        return float(maximum) * 0.75
    return float(maximum) * 0.5


def volume_component(
    row: Any,
    maximum: float = 15.0,
    intermediate_fraction: float = 2 / 3,
) -> float:
    """Score volume spikes, above-average volume, and quiet volume."""
    volume = float(row["volume"])
    average = float(row["volume_sma20"])
    if average <= 0:
        return 0.0
    if volume > 2 * average:
        return float(maximum)
    if volume >= average:
        return float(maximum) * float(intermediate_fraction)
    return float(maximum) / 3


def regime_fit_component(
    row: Any,
    maximum: float = 10.0,
    signal_strategy: str = "MOMENTUM",
) -> float:
    """Score whether the configured strategy matches the detected regime."""
    regime = str(row["regime"]).upper()
    strategy = signal_strategy.upper()
    matches = {
        "MOMENTUM": {"TRENDING_UP", "TRENDING_DOWN"},
        "GRID": {"RANGING"},
        "MEAN_REVERSION": {"VOLATILE"},
    }
    return float(maximum) if regime in matches.get(strategy, set()) else 0.0


def calculate_signal_score(
    row: Any,
    weights: Optional[Mapping[str, float]] = None,
    *,
    signal_strategy: str = "MOMENTUM",
    volume_intermediate_fraction: float = 2 / 3,
) -> float:
    """Calculate the configurable 0-100 composite score for one row."""
    configured = dict(weights or DEFAULT_WEIGHTS)
    if abs(sum(configured.values()) - 1.0) > 1e-9:
        raise ValueError("Signal weights must sum to 1.0")
    maxima = {name: float(value) * 100 for name, value in configured.items()}
    score = (
        trend_component(row, maxima["trend"])
        + momentum_component(row, maxima["momentum"])
        + volatility_component(row, maxima["volatility"])
        + volume_component(
            row,
            maxima["volume"],
            intermediate_fraction=volume_intermediate_fraction,
        )
        + regime_fit_component(row, maxima["regime_fit"], signal_strategy)
    )
    return float(np.clip(score, 0, 100))


def classify_zone(
    signal_score: float,
    thresholds: Optional[Mapping[str, int]] = None,
) -> str:
    """Classify a numeric score as ENTER, PREPARE, or NO_TRADE."""
    configured = dict(thresholds or DEFAULT_THRESHOLDS)
    score = float(signal_score)
    if score >= int(configured["enter_min"]):
        return "ENTER"
    if score >= int(configured["prepare_min"]):
        return "PREPARE"
    return "NO_TRADE"


def add_signal_scores_to_df(
    df: pd.DataFrame,
    weights_config: Optional[Mapping[str, Any]] = None,
) -> pd.DataFrame:
    """Add component scores, total score, and zone using vectorized operations."""
    config = dict(weights_config or {})
    weights = dict(config.get("signal_score_weights", DEFAULT_WEIGHTS))
    thresholds = dict(config.get("zone_thresholds", DEFAULT_THRESHOLDS))
    scoring = dict(config.get("scoring", {}))
    if abs(sum(float(value) for value in weights.values()) - 1.0) > 1e-9:
        raise ValueError("Signal weights must sum to 1.0")
    result = df.copy()
    maxima = {name: float(value) * 100 for name, value in weights.items()}

    aligned = (
        (result["close"] > result["ema20"]) & (result["ema20"] > result["ema50"])
    ) | (
        (result["close"] < result["ema20"]) & (result["ema20"] < result["ema50"])
    )
    ema_trend = ~np.isclose(result["ema20"], result["ema50"])
    result["trend_component"] = np.select(
        [aligned, ema_trend],
        [maxima["trend"], maxima["trend"] * 0.5],
        default=0.0,
    )

    healthy_rsi = result["rsi14"].between(40, 70, inclusive="both")
    positive_macd = result["macd_hist"] > 0
    result["momentum_component"] = np.select(
        [healthy_rsi & positive_macd, healthy_rsi | positive_macd],
        [maxima["momentum"], maxima["momentum"] * 0.2],
        default=0.0,
    )

    result["volatility_component"] = np.select(
        [result["adx14"] > 30, result["adx14"] > 20],
        [maxima["volatility"], maxima["volatility"] * 0.75],
        default=maxima["volatility"] * 0.5,
    )

    average = result["volume_sma20"]
    intermediate = float(scoring.get("volume_intermediate_fraction", 2 / 3))
    result["volume_component"] = np.select(
        [result["volume"] > 2 * average, result["volume"] >= average],
        [maxima["volume"], maxima["volume"] * intermediate],
        default=maxima["volume"] / 3,
    )
    result.loc[average <= 0, "volume_component"] = 0.0

    strategy = str(scoring.get("signal_strategy", "MOMENTUM")).upper()
    matching_regimes = {
        "MOMENTUM": {"TRENDING_UP", "TRENDING_DOWN"},
        "GRID": {"RANGING"},
        "MEAN_REVERSION": {"VOLATILE"},
    }.get(strategy, set())
    result["regime_component"] = np.where(
        result["regime"].isin(matching_regimes),
        maxima["regime_fit"],
        0.0,
    )
    component_columns = [
        "trend_component",
        "momentum_component",
        "volatility_component",
        "volume_component",
        "regime_component",
    ]
    result["signal_score"] = result[component_columns].sum(axis=1).clip(0, 100)
    result["zone"] = np.select(
        [
            result["signal_score"] >= int(thresholds["enter_min"]),
            result["signal_score"] >= int(thresholds["prepare_min"]),
        ],
        ["ENTER", "PREPARE"],
        default="NO_TRADE",
    )
    return result


def calculate_forward_returns(df: pd.DataFrame) -> pd.DataFrame:
    """Add next-candle and six-candle prices/returns, then drop incomplete rows."""
    result = df.copy()
    result["next_4h_price"] = result["close"].shift(-1)
    result["next_24h_price"] = result["close"].shift(-6)
    result["next_4h_return"] = (result["next_4h_price"] / result["close"]) - 1
    result["next_24h_return"] = (result["next_24h_price"] / result["close"]) - 1
    return result.dropna(
        subset=["next_4h_price", "next_24h_price", "next_4h_return", "next_24h_return"]
    ).reset_index(drop=True)


def export_enriched_data(
    df: pd.DataFrame,
    asset: str,
    output_dir: Union[str, Path] = "data/processed",
) -> Path:
    """Export a complete, null-free enriched asset dataset."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    result = df.copy()
    if "asset" not in result.columns:
        result.insert(1 if "timestamp" in result.columns else 0, "asset", asset.upper())
    required = {
        "timestamp",
        "asset",
        "close",
        "signal_score",
        "zone",
        "next_4h_return",
        "next_24h_return",
    }
    missing = required - set(result.columns)
    if missing:
        raise ValueError(f"Cannot export enriched data; missing {sorted(missing)}")
    if result.isna().any().any():
        null_columns = result.columns[result.isna().any()].tolist()
        raise ValueError(f"Cannot export enriched data with null columns: {null_columns}")
    file_path = output_path / f"{asset.upper()}_4h_enriched.csv"
    result.to_csv(file_path, index=False, date_format="%Y-%m-%d %H:%M:%S")
    return file_path
