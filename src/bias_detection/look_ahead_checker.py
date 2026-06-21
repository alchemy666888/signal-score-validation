"""Detect future-data leakage in signal calculations."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple, Union

import pandas as pd


AuditRecord = Dict[str, Any]
PathLike = Union[str, Path]
_TIME_KEYS = ("available_at", "candle_close_time", "timestamp", "data_time", "time")


def _as_utc_naive(value: Any, label: str) -> pd.Timestamp:
    """Parse a timestamp and normalize aware values to naive UTC."""
    try:
        timestamp = pd.Timestamp(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} is not a valid timestamp: {value!r}") from exc
    if pd.isna(timestamp):
        raise ValueError(f"{label} cannot be NaT")
    if timestamp.tzinfo is not None:
        timestamp = timestamp.tz_convert("UTC").tz_localize(None)
    return timestamp


def _iso(value: pd.Timestamp) -> str:
    return value.isoformat(sep=" ")


def validate_candle_closure_time(timestamp: Any) -> Tuple[bool, str]:
    """Check that a signal occurs exactly on a four-hour UTC boundary.

    Naive timestamps are interpreted as UTC. Timezone-aware values are converted
    to UTC before validation.
    """
    try:
        signal_time = _as_utc_naive(timestamp, "signal timestamp")
    except ValueError as exc:
        return False, str(exc)
    if (
        signal_time.hour % 4 == 0
        and signal_time.minute == 0
        and signal_time.second == 0
        and signal_time.microsecond == 0
        and signal_time.nanosecond == 0
    ):
        return True, ""
    return (
        False,
        f"Signal time {_iso(signal_time)} is not a completed 4H UTC boundary",
    )


def _data_metadata(name: str, value: Any) -> Tuple[Any, Mapping[str, Any]]:
    if isinstance(value, Mapping):
        for key in _TIME_KEYS:
            if key in value:
                candidate = value[key]
                if key == "timestamp" and "candle_close_time" in value:
                    candidate = value["candle_close_time"]
                return candidate, value
        return None, value
    return value, {"field": name}


def validate_data_timestamp(
    signal_time: Any,
    data_dict: Mapping[str, Any],
) -> Tuple[bool, List[Dict[str, Any]]]:
    """Verify every input was available no later than the signal time.

    A data value may be a timestamp directly or metadata such as::

        {
            "timestamp": candle_open,
            "candle_close_time": candle_close,
            "field": "high",
        }

    When ``candle_close_time`` is present it is treated as the availability
    boundary. This prevents a completed candle's high/low from being treated as
    known at the candle's opening timestamp.
    """
    if not isinstance(data_dict, Mapping):
        raise TypeError("data_dict must be a mapping of data names to timestamps")
    normalized_signal = _as_utc_naive(signal_time, "signal time")
    violations: List[Dict[str, Any]] = []

    for name, value in data_dict.items():
        candidate, metadata = _data_metadata(str(name), value)
        if candidate is None:
            violations.append(
                {
                    "indicator": str(name),
                    "type": "missing_timestamp",
                    "signal_time": _iso(normalized_signal),
                    "message": "No timestamp or availability time was provided",
                }
            )
            continue
        try:
            data_time = _as_utc_naive(candidate, f"{name} timestamp")
        except ValueError as exc:
            violations.append(
                {
                    "indicator": str(name),
                    "type": "invalid_timestamp",
                    "signal_time": _iso(normalized_signal),
                    "message": str(exc),
                }
            )
            continue

        if metadata.get("candle_closed") is False:
            violations.append(
                {
                    "indicator": str(name),
                    "type": "incomplete_candle",
                    "data_time": _iso(data_time),
                    "signal_time": _iso(normalized_signal),
                    "message": "Data came from a candle that was not closed",
                }
            )
            continue

        if data_time > normalized_signal:
            seconds_ahead = (data_time - normalized_signal).total_seconds()
            violations.append(
                {
                    "indicator": str(name),
                    "type": "future_data",
                    "data_time": _iso(data_time),
                    "signal_time": _iso(normalized_signal),
                    "hours_ahead": seconds_ahead / 3600,
                    "message": (
                        f"{name} was available {seconds_ahead / 3600:.3f} hours "
                        "after the signal"
                    ),
                }
            )

    return not violations, violations


def audit_trail_log(
    signal_id: Any,
    signal_time: Any,
    data_used: Mapping[str, Any],
    audit_file: Optional[PathLike] = None,
) -> AuditRecord:
    """Create an auditable timing record and optionally append it as JSONL."""
    normalized_signal = _as_utc_naive(signal_time, "signal time")
    closure_valid, closure_error = validate_candle_closure_time(normalized_signal)
    data_valid, violations = validate_data_timestamp(normalized_signal, data_used)
    if not closure_valid:
        violations.insert(
            0,
            {
                "indicator": "signal_time",
                "type": "invalid_candle_boundary",
                "signal_time": _iso(normalized_signal),
                "message": closure_error,
            },
        )

    normalized_data: Dict[str, Any] = {}
    for name, value in data_used.items():
        candidate, metadata = _data_metadata(str(name), value)
        item: Dict[str, Any] = {}
        if candidate is not None:
            try:
                item["available_at"] = _iso(
                    _as_utc_naive(candidate, f"{name} timestamp")
                )
            except ValueError:
                item["available_at"] = str(candidate)
        for key in ("field", "source", "candle_closed"):
            if key in metadata:
                item[key] = metadata[key]
        normalized_data[str(name)] = item

    record: AuditRecord = {
        "signal_id": str(signal_id),
        "signal_time": _iso(normalized_signal),
        "candle_boundary_valid": closure_valid,
        "data_timing_valid": data_valid,
        "is_valid": closure_valid and data_valid,
        "data_used": normalized_data,
        "violations": violations,
    }
    if audit_file is not None:
        path = Path(audit_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
    return record


def _coerce_audit_records(all_signals: Iterable[Any]) -> List[AuditRecord]:
    records: List[AuditRecord] = []
    for index, signal in enumerate(all_signals, start=1):
        if not isinstance(signal, Mapping):
            raise TypeError("Each signal or audit record must be a mapping")
        if "is_valid" in signal and "violations" in signal:
            records.append(dict(signal))
            continue
        signal_time = signal.get("signal_time", signal.get("timestamp"))
        data_used = signal.get("data_used", signal.get("data_timestamps"))
        if signal_time is None or data_used is None:
            raise ValueError(
                "Raw signals require signal_time/timestamp and data_used/data_timestamps"
            )
        records.append(
            audit_trail_log(
                signal.get("signal_id", signal.get("id", index)),
                signal_time,
                data_used,
            )
        )
    return records


def generate_look_ahead_report(all_signals: Iterable[Any]) -> Dict[str, Any]:
    """Summarize timing audits with signal-level pass/fail counts."""
    records = _coerce_audit_records(all_signals)
    signals_analyzed = len(records)
    bad_records = [record for record in records if not bool(record.get("is_valid"))]
    signals_with_violations = len(bad_records)
    violation_count = sum(len(record.get("violations", [])) for record in records)
    clean_signals = signals_analyzed - signals_with_violations
    clean_pct = clean_signals / signals_analyzed if signals_analyzed else 1.0
    passed = signals_with_violations == 0
    icon = "✓" if passed else "✗"
    summary = (
        f"{icon} {signals_analyzed:,} signals analyzed, "
        f"{violation_count:,} violations found, {clean_pct:.2%} clean"
    )
    return {
        "check": "look_ahead_bias",
        "passed": passed,
        "signals_analyzed": signals_analyzed,
        "clean_signals": clean_signals,
        "signals_with_violations": signals_with_violations,
        "violations_found": violation_count,
        "clean_pct": clean_pct,
        "summary": summary,
        "violations": [
            {
                "signal_id": record.get("signal_id"),
                "signal_time": record.get("signal_time"),
                "details": record.get("violations", []),
            }
            for record in bad_records
        ],
    }


class LookAheadChecker:
    """Stateful timing validator that keeps an audit trail."""

    def __init__(self, audit_file: Optional[PathLike] = None) -> None:
        self.audit_file = Path(audit_file) if audit_file is not None else None
        self.audit_logs: List[AuditRecord] = []

    @property
    def violations(self) -> List[Dict[str, Any]]:
        return [
            violation
            for record in self.audit_logs
            for violation in record.get("violations", [])
        ]

    def check_signal(
        self,
        signal_timestamp: Any,
        data_used: Mapping[str, Any],
        signal_id: Optional[Any] = None,
    ) -> Tuple[bool, List[Dict[str, Any]]]:
        """Validate and record one signal."""
        record = audit_trail_log(
            signal_id if signal_id is not None else len(self.audit_logs) + 1,
            signal_timestamp,
            data_used,
            self.audit_file,
        )
        self.audit_logs.append(record)
        return bool(record["is_valid"]), list(record["violations"])

    def validate_signal(self, signal: Mapping[str, Any]) -> bool:
        """Validate a signal mapping used by an integration pipeline."""
        signal_time = signal.get("signal_time", signal.get("timestamp"))
        data_used = signal.get("data_used", signal.get("data_timestamps"))
        if signal_time is None or data_used is None:
            raise ValueError(
                "Signal requires signal_time/timestamp and data_used/data_timestamps"
            )
        is_valid, _ = self.check_signal(
            signal_time,
            data_used,
            signal.get("signal_id", signal.get("id")),
        )
        return is_valid

    def audit_dataframe(
        self,
        frame: pd.DataFrame,
        *,
        asset: Optional[str] = None,
        timestamp_column: str = "timestamp",
        data_columns: Optional[Iterable[str]] = None,
        candle_duration: Any = "4h",
        timestamp_represents_open: bool = True,
    ) -> List[AuditRecord]:
        """Audit every scored row using explicit candle availability times.

        Market-data APIs commonly timestamp candles at their open. In that case,
        the high, low, close, volume, and derived indicators become available one
        candle duration later. Set ``timestamp_represents_open=False`` when the
        source already stores candle-close timestamps.
        """
        if timestamp_column not in frame:
            raise ValueError(f"Data is missing timestamp column {timestamp_column!r}")
        selected_columns = list(
            data_columns
            if data_columns is not None
            else [
                column
                for column in frame.columns
                if column
                not in {
                    timestamp_column,
                    "asset",
                    "signal_score",
                    "zone",
                    "next_4h_price",
                    "next_24h_price",
                    "next_4h_return",
                    "next_24h_return",
                }
            ]
        )
        missing = set(selected_columns) - set(frame.columns)
        if missing:
            raise ValueError(f"Data is missing audit columns: {sorted(missing)}")
        duration = pd.Timedelta(candle_duration)
        if duration <= pd.Timedelta(0):
            raise ValueError("candle_duration must be positive")

        new_records: List[AuditRecord] = []
        for index, row in frame.iterrows():
            candle_time = _as_utc_naive(
                row[timestamp_column], f"row {index} timestamp"
            )
            signal_time = (
                candle_time + duration if timestamp_represents_open else candle_time
            )
            data_used = {
                column: {
                    "timestamp": candle_time,
                    "candle_close_time": signal_time,
                    "field": column,
                    "source": str(asset or row.get("asset", "unknown")),
                    "candle_closed": True,
                }
                for column in selected_columns
            }
            signal_id = f"{asset or row.get('asset', 'signal')}:{index}"
            self.check_signal(signal_time, data_used, signal_id)
            new_records.append(self.audit_logs[-1])
        return new_records

    def report(self) -> Dict[str, Any]:
        return generate_look_ahead_report(self.audit_logs)
