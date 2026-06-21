from pathlib import Path

import pandas as pd
import pytest

from src import fetch_data
from src.fetch_data import (
    UnsupportedSymbolError,
    download_all_assets,
    fetch_binance_klines,
    fill_gaps,
    load_raw_data,
    normalize_ohlcv,
    validate_completeness,
    validate_data,
)


def test_validate_complete_candles(synthetic_ohlcv):
    valid, gaps, nulls = validate_completeness(synthetic_ohlcv)
    assert valid
    assert gaps == 0
    assert nulls == 0
    assert validate_data(synthetic_ohlcv)[0]


def test_detect_and_fill_single_gap(synthetic_ohlcv):
    frame = synthetic_ohlcv.drop(index=50).reset_index(drop=True)
    valid, gaps, _ = validate_completeness(frame)
    assert not valid
    assert gaps == 1
    repaired = fill_gaps(frame, max_gap_hours=4)
    assert len(repaired) == len(synthetic_ohlcv)
    assert validate_completeness(repaired)[0]


def test_normalize_removes_duplicate_and_sorts(synthetic_ohlcv):
    duplicated = pd.concat(
        [synthetic_ohlcv.iloc[::-1], synthetic_ohlcv.iloc[[10]]],
        ignore_index=True,
    )
    normalized = normalize_ohlcv(duplicated)
    assert len(normalized) == len(synthetic_ohlcv)
    assert normalized["timestamp"].is_monotonic_increasing


class _FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code
        self.headers = {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class _FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, params, timeout):
        self.calls.append((url, params, timeout))
        return self.responses.pop(0)

    def close(self):
        return None


def _kline(open_time, close_price):
    return [
        open_time,
        str(close_price - 1),
        str(close_price + 1),
        str(close_price - 2),
        str(close_price),
        "100",
        open_time + (4 * 60 * 60 * 1000) - 1,
        "0",
        1,
        "0",
        "0",
        "0",
    ]


def test_fetch_binance_klines_parses_public_response():
    end = pd.Timestamp("2025-02-01 00:00:00")
    first = int(pd.Timestamp("2025-01-31 12:00:00").timestamp() * 1000)
    session = _FakeSession([_FakeResponse([_kline(first, 100), _kline(first + 14400000, 102)])])
    candles = fetch_binance_klines(
        "BTCUSDT",
        months=1,
        session=session,
        base_urls=["https://example.test"],
        end_time=end,
    )
    assert len(candles) == 2
    assert candles[0]["close"] == 100
    assert session.calls[0][1]["limit"] == 1000


def test_fetch_rejects_unsupported_symbol():
    session = _FakeSession([_FakeResponse({"code": -1121, "msg": "Invalid symbol."}, 400)])
    with pytest.raises(UnsupportedSymbolError):
        fetch_binance_klines(
            "NOTREAL",
            months=1,
            session=session,
            base_urls=["https://example.test"],
            end_time=pd.Timestamp("2025-02-01"),
        )


def test_download_cache_and_load(monkeypatch, tmp_path: Path):
    end = pd.Timestamp.now(tz="UTC").tz_localize(None).floor("4h")
    timestamps = pd.date_range(end=end - pd.Timedelta(hours=4), periods=200, freq="4h")
    candles = [
        {
            "timestamp": timestamp,
            "open": 100 + index,
            "high": 102 + index,
            "low": 99 + index,
            "close": 101 + index,
            "volume": 1000 + index,
        }
        for index, timestamp in enumerate(timestamps)
    ]
    monkeypatch.setattr(fetch_data, "fetch_binance_klines", lambda *args, **kwargs: candles)
    statuses = {}
    result = download_all_assets(
        ["TESTUSDT"],
        months=1,
        cache_dir=tmp_path / "cache",
        raw_dir=tmp_path / "raw",
        minimum_candles=3,
        request_delay=0,
        status_report=statuses,
    )
    assert "TESTUSDT" in result
    assert statuses["TESTUSDT"]["source"] == "api"
    loaded = load_raw_data("TESTUSDT", tmp_path / "raw")
    assert len(loaded) == 200

    monkeypatch.setattr(
        fetch_data,
        "fetch_binance_klines",
        lambda *args, **kwargs: pytest.fail("cache should have been used"),
    )
    cached_status = {}
    cached = download_all_assets(
        ["TESTUSDT"],
        months=1,
        cache_dir=tmp_path / "cache",
        raw_dir=tmp_path / "raw",
        minimum_candles=3,
        request_delay=0,
        status_report=cached_status,
    )
    assert "TESTUSDT" in cached
    assert cached_status["TESTUSDT"]["source"] == "cache"


def test_download_records_unsupported_symbol(monkeypatch, tmp_path: Path):
    def unsupported(*args, **kwargs):
        raise UnsupportedSymbolError("Invalid symbol")

    monkeypatch.setattr(fetch_data, "fetch_binance_klines", unsupported)
    statuses = {}
    result = download_all_assets(
        ["NOTREAL"],
        cache_dir=tmp_path / "cache",
        raw_dir=tmp_path / "raw",
        request_delay=0,
        status_report=statuses,
    )
    assert result == {}
    assert statuses["NOTREAL"]["status"] == "unsupported"
