"""Phase 2 technical indicators implemented with pandas and NumPy."""

from __future__ import annotations

from typing import Tuple

import numpy as np
import pandas as pd


INDICATOR_COLUMNS = [
    "ema20",
    "ema50",
    "rsi14",
    "macd",
    "macd_signal",
    "macd_hist",
    "atr14",
    "adx14",
    "bb_upper",
    "bb_middle",
    "bb_lower",
    "bb_width",
    "volume_sma20",
]


def calculate_ema(df: pd.DataFrame, period: int) -> pd.Series:
    """Calculate an exponential moving average."""
    if period <= 0:
        raise ValueError("EMA period must be positive")
    return df["close"].astype(float).ewm(span=period, adjust=False).mean()


def calculate_rsi(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Calculate Wilder's Relative Strength Index."""
    if period <= 0:
        raise ValueError("RSI period must be positive")
    close = df["close"].astype(float)
    delta = close.diff()
    gains = delta.clip(lower=0)
    losses = -delta.clip(upper=0)
    average_gain = gains.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    average_loss = losses.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    relative_strength = average_gain / average_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + relative_strength))
    rsi = rsi.mask((average_loss == 0) & (average_gain > 0), 100.0)
    rsi = rsi.mask((average_loss == 0) & (average_gain == 0), 50.0)
    return rsi.clip(0, 100)


def calculate_macd(
    df: pd.DataFrame,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> pd.DataFrame:
    """Return MACD line, signal line, and histogram."""
    if min(fast, slow, signal) <= 0 or fast >= slow:
        raise ValueError("MACD periods must be positive and fast must be below slow")
    close = df["close"].astype(float)
    fast_ema = close.ewm(span=fast, adjust=False).mean()
    slow_ema = close.ewm(span=slow, adjust=False).mean()
    macd = fast_ema - slow_ema
    macd_signal = macd.ewm(span=signal, adjust=False).mean()
    return pd.DataFrame(
        {
            "macd": macd,
            "macd_signal": macd_signal,
            "macd_hist": macd - macd_signal,
        },
        index=df.index,
    )


def _true_range(df: pd.DataFrame) -> pd.Series:
    previous_close = df["close"].astype(float).shift(1)
    ranges = pd.concat(
        [
            df["high"].astype(float) - df["low"].astype(float),
            (df["high"].astype(float) - previous_close).abs(),
            (df["low"].astype(float) - previous_close).abs(),
        ],
        axis=1,
    )
    return ranges.max(axis=1)


def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Calculate Wilder's Average True Range."""
    if period <= 0:
        raise ValueError("ATR period must be positive")
    return _true_range(df).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()


def calculate_adx(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Calculate Wilder's Average Directional Index."""
    if period <= 0:
        raise ValueError("ADX period must be positive")
    high = df["high"].astype(float)
    low = df["low"].astype(float)
    up_move = high.diff()
    down_move = -low.diff()
    plus_dm = pd.Series(
        np.where((up_move > down_move) & (up_move > 0), up_move, 0.0),
        index=df.index,
        dtype=float,
    )
    minus_dm = pd.Series(
        np.where((down_move > up_move) & (down_move > 0), down_move, 0.0),
        index=df.index,
        dtype=float,
    )
    atr = calculate_atr(df, period)
    smoothed_plus = plus_dm.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    smoothed_minus = minus_dm.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    plus_di = 100 * smoothed_plus / atr.replace(0, np.nan)
    minus_di = 100 * smoothed_minus / atr.replace(0, np.nan)
    denominator = (plus_di + minus_di).replace(0, np.nan)
    dx = 100 * (plus_di - minus_di).abs() / denominator
    return dx.ewm(alpha=1 / period, adjust=False, min_periods=period).mean().clip(0, 100)


def calculate_bollinger_bands(
    df: pd.DataFrame,
    period: int = 20,
    std_dev: float = 2.0,
) -> pd.DataFrame:
    """Return Bollinger upper, middle, and lower bands."""
    if period <= 0 or std_dev <= 0:
        raise ValueError("Bollinger period and standard deviation must be positive")
    close = df["close"].astype(float)
    middle = close.rolling(period, min_periods=period).mean()
    rolling_std = close.rolling(period, min_periods=period).std(ddof=0)
    return pd.DataFrame(
        {
            "bb_upper": middle + (std_dev * rolling_std),
            "bb_middle": middle,
            "bb_lower": middle - (std_dev * rolling_std),
        },
        index=df.index,
    )


def calculate_all_indicators(
    df: pd.DataFrame,
    *,
    drop_warmup: bool = False,
) -> pd.DataFrame:
    """Add every required indicator to a copy of an OHLCV frame."""
    required = {"open", "high", "low", "close", "volume"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns for indicator calculation: {sorted(missing)}")
    result = df.copy()
    result["ema20"] = calculate_ema(result, 20)
    result["ema50"] = calculate_ema(result, 50)
    result["rsi14"] = calculate_rsi(result, 14)
    result = result.join(calculate_macd(result, 12, 26, 9))
    result["atr14"] = calculate_atr(result, 14)
    result["adx14"] = calculate_adx(result, 14)
    result = result.join(calculate_bollinger_bands(result, 20, 2.0))
    result["bb_width"] = (
        (result["bb_upper"] - result["bb_lower"])
        / result["bb_middle"].replace(0, np.nan)
    )
    result["volume_sma20"] = result["volume"].astype(float).rolling(20, min_periods=20).mean()
    result.replace([np.inf, -np.inf], np.nan, inplace=True)
    if drop_warmup:
        result = result.dropna(subset=INDICATOR_COLUMNS).reset_index(drop=True)
    return result


def validate_indicator_ranges(df: pd.DataFrame) -> Tuple[bool, str]:
    """Check that calculated indicators are finite and in expected ranges."""
    missing = set(INDICATOR_COLUMNS) - set(df.columns)
    if missing:
        return False, f"missing indicator columns: {sorted(missing)}"
    if df[INDICATOR_COLUMNS].isna().any().any():
        return False, "indicator columns contain null values"
    numeric = df[INDICATOR_COLUMNS].to_numpy(dtype=float)
    if not np.isfinite(numeric).all():
        return False, "indicator columns contain non-finite values"
    if not df["rsi14"].between(0, 100).all():
        return False, "RSI is outside 0-100"
    if not df["adx14"].between(0, 100).all():
        return False, "ADX is outside 0-100"
    if (df["atr14"] < 0).any() or (df["bb_width"] < 0).any():
        return False, "ATR or Bollinger width is negative"
    return True, "all indicator values are valid"
