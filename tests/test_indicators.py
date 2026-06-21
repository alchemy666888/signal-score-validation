import numpy as np

from src.indicators import (
    calculate_all_indicators,
    calculate_ema,
    calculate_macd,
    validate_indicator_ranges,
)


def test_ema_calculation(synthetic_ohlcv):
    ema = calculate_ema(synthetic_ohlcv, 20)
    assert len(ema) == len(synthetic_ohlcv)
    assert np.isfinite(ema).all()
    assert ema.min() >= synthetic_ohlcv["close"].min() - 1
    assert ema.max() <= synthetic_ohlcv["close"].max() + 1


def test_all_indicator_ranges(synthetic_ohlcv):
    enriched = calculate_all_indicators(synthetic_ohlcv, drop_warmup=True)
    valid, message = validate_indicator_ranges(enriched)
    assert valid, message
    assert enriched["rsi14"].between(0, 100).all()
    assert enriched["adx14"].between(0, 100).all()
    assert (enriched["atr14"] > 0).all()


def test_macd_histogram_identity(synthetic_ohlcv):
    macd = calculate_macd(synthetic_ohlcv)
    assert np.allclose(
        macd["macd_hist"],
        macd["macd"] - macd["macd_signal"],
    )
