from datetime import datetime, timezone

import pandas as pd

from src.bias_detection.look_ahead_checker import (
    LookAheadChecker,
    audit_trail_log,
    generate_look_ahead_report,
    validate_candle_closure_time,
    validate_data_timestamp,
)


def test_candle_closure_requires_four_hour_utc_boundary():
    assert validate_candle_closure_time(datetime(2025, 6, 20, 16))[0]
    assert not validate_candle_closure_time(datetime(2025, 6, 20, 16, 1))[0]
    assert validate_candle_closure_time(
        datetime(2025, 6, 21, 0, tzinfo=timezone.utc)
    )[0]


def test_future_data_fails_and_equal_time_passes():
    signal_time = datetime(2025, 6, 20, 16)
    valid, violations = validate_data_timestamp(
        signal_time, {"ema20": datetime(2025, 6, 20, 20)}
    )
    assert not valid
    assert violations[0]["type"] == "future_data"
    assert violations[0]["hours_ahead"] == 4

    valid, violations = validate_data_timestamp(
        signal_time, {"ema20": datetime(2025, 6, 20, 16)}
    )
    assert valid
    assert violations == []


def test_candle_close_metadata_prevents_intracandle_high_leakage():
    valid, violations = validate_data_timestamp(
        datetime(2025, 6, 20, 16),
        {
            "high": {
                "timestamp": datetime(2025, 6, 20, 16),
                "candle_close_time": datetime(2025, 6, 20, 20),
                "field": "high",
            }
        },
    )
    assert not valid
    assert violations[0]["data_time"].endswith("20:00:00")


def test_audit_trail_and_report_count_bad_signals_not_only_violations(tmp_path):
    audit_file = tmp_path / "look_ahead.jsonl"
    clean = audit_trail_log(
        "clean",
        datetime(2025, 6, 20, 16),
        {"close": datetime(2025, 6, 20, 16)},
        audit_file,
    )
    bad = audit_trail_log(
        "bad",
        datetime(2025, 6, 20, 16),
        {
            "high": datetime(2025, 6, 20, 20),
            "low": datetime(2025, 6, 20, 20),
        },
        audit_file,
    )
    report = generate_look_ahead_report([clean, bad])
    assert report["signals_analyzed"] == 2
    assert report["signals_with_violations"] == 1
    assert report["violations_found"] == 2
    assert report["clean_pct"] == 0.5
    assert not report["passed"]
    assert len(audit_file.read_text(encoding="utf-8").splitlines()) == 2


def test_stateful_checker_generates_clean_summary():
    checker = LookAheadChecker()
    is_valid, violations = checker.check_signal(
        datetime(2025, 6, 20, 16),
        {"rsi14": datetime(2025, 6, 20, 16)},
        signal_id="signal-1",
    )
    assert is_valid
    assert violations == []
    assert checker.report()["summary"].startswith("✓ 1 signals analyzed")


def test_dataframe_audit_treats_api_timestamp_as_candle_open():
    checker = LookAheadChecker()
    frame = pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-06-20 12:00", periods=2, freq="4h"),
            "high": [101, 102],
            "low": [99, 100],
            "close": [100, 101],
            "signal_score": [60, 70],
            "zone": ["PREPARE", "ENTER"],
        }
    )
    records = checker.audit_dataframe(frame, asset="BTCUSDT")
    assert len(records) == 2
    assert records[0]["signal_time"].endswith("16:00:00")
    assert checker.report()["passed"]
