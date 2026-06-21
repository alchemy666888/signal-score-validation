from __future__ import annotations

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def synthetic_ohlcv() -> pd.DataFrame:
    periods = 420
    timestamp = pd.date_range("2025-01-01", periods=periods, freq="4h")
    index = np.arange(periods, dtype=float)
    close = 100 + (index * 0.035) + (2.5 * np.sin(index / 8))
    open_price = np.r_[close[0], close[:-1]]
    high = np.maximum(open_price, close) + 0.8
    low = np.minimum(open_price, close) - 0.8
    volume = 1000 + (200 * np.sin(index / 5)) + ((index % 37 == 0) * 1500)
    return pd.DataFrame(
        {
            "timestamp": timestamp,
            "open": open_price,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        }
    )
