import pandas as pd

from src.regime_detector import add_regime_to_df, detect_regime


def _row(close, ema20, ema50, adx14, bb_width):
    return pd.Series(
        {
            "close": close,
            "ema20": ema20,
            "ema50": ema50,
            "adx14": adx14,
            "bb_width": bb_width,
        }
    )


def test_each_regime():
    assert detect_regime(_row(110, 105, 100, 35, 0.12)) == "TRENDING_UP"
    assert detect_regime(_row(90, 95, 100, 35, 0.12)) == "TRENDING_DOWN"
    assert detect_regime(_row(100, 101, 99, 18, 0.05)) == "RANGING"
    assert detect_regime(_row(100, 101, 99, 22, 0.20)) == "VOLATILE"
    assert detect_regime(_row(100, 101, 99, 28, 0.12)) == "MIXED"


def test_vectorized_regimes_match_single_row_logic():
    frame = pd.DataFrame(
        [
            _row(110, 105, 100, 35, 0.12),
            _row(90, 95, 100, 35, 0.12),
            _row(100, 101, 99, 18, 0.05),
        ]
    )
    enriched = add_regime_to_df(frame)
    assert enriched["regime"].tolist() == ["TRENDING_UP", "TRENDING_DOWN", "RANGING"]
