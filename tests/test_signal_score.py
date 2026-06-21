import pandas as pd

from config import load_weights
from src.signal_score import (
    add_signal_scores_to_df,
    calculate_forward_returns,
    calculate_signal_score,
    classify_zone,
    export_enriched_data,
    momentum_component,
    regime_fit_component,
    trend_component,
    volatility_component,
    volume_component,
)


def test_maximum_signal_score():
    row = pd.Series(
        {
            "close": 110,
            "ema20": 105,
            "ema50": 100,
            "rsi14": 55,
            "macd_hist": 1,
            "adx14": 35,
            "volume": 250,
            "volume_sma20": 100,
            "regime": "TRENDING_UP",
        }
    )
    assert calculate_signal_score(row) == 100


def test_zone_boundaries():
    assert classify_zone(100) == "ENTER"
    assert classify_zone(65) == "ENTER"
    assert classify_zone(64.99) == "PREPARE"
    assert classify_zone(50) == "PREPARE"
    assert classify_zone(49.99) == "NO_TRADE"


def test_vectorized_scores_and_forward_returns(synthetic_ohlcv):
    frame = synthetic_ohlcv.iloc[:20].copy()
    frame["ema20"] = frame["close"] - 1
    frame["ema50"] = frame["close"] - 2
    frame["rsi14"] = 55
    frame["macd_hist"] = 1
    frame["adx14"] = 35
    frame["volume_sma20"] = 1000
    frame["regime"] = "TRENDING_UP"
    scored = add_signal_scores_to_df(frame, load_weights())
    assert scored["signal_score"].between(0, 100).all()
    assert set(scored["zone"]) == {"ENTER"}
    forward = calculate_forward_returns(scored)
    assert len(forward) == len(scored) - 6
    expected = (scored.loc[1, "close"] / scored.loc[0, "close"]) - 1
    assert forward.loc[0, "next_4h_return"] == expected


def test_component_branches():
    row = pd.Series(
        {
            "close": 100,
            "ema20": 101,
            "ema50": 99,
            "rsi14": 20,
            "macd_hist": -1,
            "adx14": 25,
            "volume": 150,
            "volume_sma20": 100,
            "regime": "RANGING",
        }
    )
    assert trend_component(row) == 15
    assert momentum_component(row) == 0
    assert volatility_component(row) == 15
    assert volume_component(row) == 10
    assert regime_fit_component(row, signal_strategy="GRID") == 10
    row["ema20"] = row["ema50"]
    row["adx14"] = 10
    row["volume"] = 50
    assert trend_component(row) == 0
    assert volatility_component(row) == 10
    assert volume_component(row) == 5


def test_export_enriched_data(tmp_path):
    frame = pd.DataFrame(
        {
            "timestamp": [pd.Timestamp("2025-01-01")],
            "asset": ["TEST"],
            "close": [100.0],
            "signal_score": [70.0],
            "zone": ["ENTER"],
            "next_4h_return": [0.01],
            "next_24h_return": [0.02],
        }
    )
    output = export_enriched_data(frame, "TEST", tmp_path)
    assert output.exists()
