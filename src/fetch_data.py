"""Phase 1: Binance candle download, caching, and validation."""

from __future__ import annotations

import logging
import re
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, MutableMapping, Optional, Sequence, Tuple, Union

import pandas as pd
import requests


LOGGER = logging.getLogger(__name__)
KLINES_PATH = "/api/v3/klines"
OHLCV_COLUMNS = ["timestamp", "open", "high", "low", "close", "volume"]


class BinanceDataError(RuntimeError):
    """Base exception for Binance data collection errors."""


class UnsupportedSymbolError(BinanceDataError):
    """Raised when Binance does not list a requested symbol."""


def interval_to_timedelta(interval: str) -> pd.Timedelta:
    """Convert a Binance interval such as ``4h`` into a pandas timedelta."""
    match = re.fullmatch(r"(\d+)([mhdw])", interval)
    if not match:
        raise ValueError(f"Unsupported Binance interval: {interval}")
    amount = int(match.group(1))
    unit = match.group(2)
    unit_map = {"m": "minutes", "h": "hours", "d": "days", "w": "weeks"}
    return pd.Timedelta(**{unit_map[unit]: amount})


def _utc_now_naive() -> pd.Timestamp:
    return pd.Timestamp.now(tz="UTC").tz_localize(None)


def _request_klines_page(
    session: requests.Session,
    base_urls: Sequence[str],
    params: Dict[str, Any],
    timeout: float,
    retries: int,
) -> List[List[Any]]:
    last_error: Optional[Exception] = None
    for attempt in range(retries):
        for base_url in base_urls:
            try:
                response = session.get(
                    f"{base_url.rstrip('/')}{KLINES_PATH}",
                    params=params,
                    timeout=timeout,
                )
                try:
                    payload = response.json()
                except ValueError:
                    payload = None

                if isinstance(payload, dict) and payload.get("code") == -1121:
                    raise UnsupportedSymbolError(str(payload.get("msg", "Invalid symbol")))
                if response.status_code in (418, 429):
                    retry_after = float(response.headers.get("Retry-After", 2 ** attempt))
                    time.sleep(max(retry_after, 1.0))
                    continue
                response.raise_for_status()
                if not isinstance(payload, list):
                    raise BinanceDataError(f"Unexpected Binance response: {payload!r}")
                return payload
            except UnsupportedSymbolError:
                raise
            except (requests.RequestException, BinanceDataError) as exc:
                last_error = exc
                LOGGER.debug("Binance request failed via %s: %s", base_url, exc)
        if attempt < retries - 1:
            time.sleep(float(2 ** attempt))
    raise BinanceDataError(f"Binance request failed after {retries} attempts: {last_error}")


def fetch_binance_klines(
    symbol: str,
    interval: str = "4h",
    months: int = 12,
    *,
    session: Optional[requests.Session] = None,
    base_urls: Optional[Sequence[str]] = None,
    timeout: float = 20,
    retries: int = 3,
    end_time: Optional[pd.Timestamp] = None,
) -> List[Dict[str, Any]]:
    """Fetch closed OHLCV candles from Binance, handling 1000-row pagination."""
    if months <= 0:
        raise ValueError("months must be positive")
    symbol = symbol.upper().strip()
    if not symbol:
        raise ValueError("symbol cannot be empty")

    candle_delta = interval_to_timedelta(interval)
    end = pd.Timestamp(end_time) if end_time is not None else _utc_now_naive()
    if end.tzinfo is not None:
        end = end.tz_convert("UTC").tz_localize(None)
    start = end - pd.DateOffset(months=months)
    start_ms = int(start.timestamp() * 1000)
    end_ms = int(end.timestamp() * 1000)
    interval_ms = int(candle_delta.total_seconds() * 1000)
    urls = tuple(base_urls or ("https://api.binance.com", "https://data-api.binance.vision"))

    owns_session = session is None
    http = session or requests.Session()
    rows: List[List[Any]] = []
    cursor = start_ms
    try:
        while cursor < end_ms:
            page = _request_klines_page(
                http,
                urls,
                {
                    "symbol": symbol,
                    "interval": interval,
                    "startTime": cursor,
                    "endTime": end_ms,
                    "limit": 1000,
                },
                timeout,
                retries,
            )
            if not page:
                break
            rows.extend(page)
            next_cursor = int(page[-1][0]) + interval_ms
            if next_cursor <= cursor:
                raise BinanceDataError("Binance pagination did not advance")
            cursor = next_cursor
            if len(page) < 1000:
                break
    finally:
        if owns_session:
            http.close()

    candles: List[Dict[str, Any]] = []
    for row in rows:
        open_time = int(row[0])
        close_time = int(row[6])
        if close_time >= end_ms:
            continue
        candles.append(
            {
                "timestamp": pd.to_datetime(open_time, unit="ms", utc=True).tz_localize(None),
                "open": float(row[1]),
                "high": float(row[2]),
                "low": float(row[3]),
                "close": float(row[4]),
                "volume": float(row[5]),
            }
        )
    deduplicated = {candle["timestamp"]: candle for candle in candles}
    return [deduplicated[key] for key in sorted(deduplicated)]


def normalize_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize raw candle columns, types, ordering, and duplicate timestamps."""
    missing = set(OHLCV_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Missing OHLCV columns: {sorted(missing)}")
    result = df.loc[:, OHLCV_COLUMNS].copy()
    result["timestamp"] = pd.to_datetime(result["timestamp"], errors="coerce", utc=True)
    result["timestamp"] = result["timestamp"].dt.tz_localize(None)
    for column in ("open", "high", "low", "close", "volume"):
        result[column] = pd.to_numeric(result[column], errors="coerce")
    return (
        result.drop_duplicates(subset=["timestamp"], keep="last")
        .sort_values("timestamp")
        .reset_index(drop=True)
    )


def validate_completeness(
    df: pd.DataFrame,
    interval: str = "4h",
) -> Tuple[bool, int, int]:
    """Return ``(is_valid, missing_candle_count, null_count)``."""
    try:
        data = normalize_ohlcv(df)
    except (TypeError, ValueError):
        return False, 0, int(df.isna().sum().sum())

    nulls = int(data[OHLCV_COLUMNS].isna().sum().sum())
    duplicate_count = int(pd.to_datetime(df["timestamp"], errors="coerce").duplicated().sum())
    expected = interval_to_timedelta(interval)
    differences = data["timestamp"].diff().dropna()
    gaps = int(
        sum(max(int(round(delta / expected)) - 1, 0) for delta in differences if delta > expected)
    )
    positive_prices = (data[["open", "high", "low", "close"]] > 0).all().all()
    valid_ranges = (
        (data["high"] >= data[["open", "close", "low"]].max(axis=1))
        & (data["low"] <= data[["open", "close", "high"]].min(axis=1))
    ).all()
    positive_volume = (data["volume"] > 0).all()
    valid = bool(
        len(data) > 0
        and nulls == 0
        and duplicate_count == 0
        and gaps == 0
        and positive_prices
        and valid_ranges
        and positive_volume
    )
    return valid, gaps, nulls


def validate_data(
    df: pd.DataFrame,
    interval: str = "4h",
    minimum_candles: int = 250,
) -> Tuple[bool, str]:
    """Validate a candle frame and return a human-readable result."""
    if len(df) < minimum_candles:
        return False, f"only {len(df)} candles; minimum is {minimum_candles}"
    valid, gaps, nulls = validate_completeness(df, interval)
    if valid:
        return True, f"{len(df)} valid candles"
    issues: List[str] = []
    if gaps:
        issues.append(f"{gaps} missing candle(s)")
    if nulls:
        issues.append(f"{nulls} null value(s)")
    data = normalize_ohlcv(df)
    if (data[["open", "high", "low", "close"]] <= 0).any().any():
        issues.append("non-positive price")
    if (data["volume"] <= 0).any():
        issues.append("non-positive volume")
    if not issues:
        issues.append("duplicates or invalid OHLC ranges")
    return False, ", ".join(issues)


def fill_gaps(
    df: pd.DataFrame,
    max_gap_hours: int = 4,
    interval: str = "4h",
) -> pd.DataFrame:
    """Interpolate small gaps while leaving larger gaps visible for validation."""
    data = normalize_ohlcv(df).set_index("timestamp")
    expected = interval_to_timedelta(interval)
    full_index = pd.date_range(data.index.min(), data.index.max(), freq=expected)
    expanded = data.reindex(full_index)
    missing = expanded["close"].isna()

    max_missing_periods = max(int(max_gap_hours / (expected.total_seconds() / 3600)), 1)
    group_ids = missing.ne(missing.shift()).cumsum()
    gap_sizes = missing.groupby(group_ids).transform("sum")
    fillable = missing & (gap_sizes <= max_missing_periods)

    interpolated = expanded.interpolate(method="linear", limit=max_missing_periods)
    for column in ("open", "high", "low", "close", "volume"):
        expanded.loc[fillable, column] = interpolated.loc[fillable, column]
    expanded.index.name = "timestamp"
    return expanded.reset_index()


def load_raw_data(
    asset: str,
    data_dir: Union[str, Path] = "data/raw",
    interval: str = "4h",
) -> pd.DataFrame:
    """Load and normalize a raw asset CSV."""
    path = Path(data_dir) / f"{asset.upper()}_{interval}.csv"
    if not path.exists():
        raise FileNotFoundError(f"Raw data not found: {path}")
    return normalize_ohlcv(pd.read_csv(path))


def _cache_is_usable(
    df: pd.DataFrame,
    months: int,
    interval: str,
    minimum_candles: int,
    now: Optional[pd.Timestamp] = None,
) -> bool:
    if len(df) < minimum_candles:
        return False
    data = normalize_ohlcv(df)
    current = now if now is not None else _utc_now_naive()
    requested_start = current - pd.DateOffset(months=months)
    freshness_limit = current - (interval_to_timedelta(interval) * 2)
    return bool(
        data["timestamp"].iloc[0] <= requested_start + interval_to_timedelta(interval)
        and data["timestamp"].iloc[-1] >= freshness_limit
    )


def download_all_assets(
    asset_list: Iterable[str],
    interval: str = "4h",
    months: int = 12,
    cache_dir: Union[str, Path] = "data/cache",
    *,
    raw_dir: Union[str, Path] = "data/raw",
    refresh: bool = False,
    minimum_candles: int = 250,
    timeout: float = 20,
    retries: int = 3,
    request_delay: float = 0.1,
    base_urls: Optional[Sequence[str]] = None,
    status_report: Optional[MutableMapping[str, Dict[str, Any]]] = None,
) -> Dict[str, pd.DataFrame]:
    """Download every supported asset and return validated frames."""
    cache_path = Path(cache_dir)
    raw_path = Path(raw_dir)
    cache_path.mkdir(parents=True, exist_ok=True)
    raw_path.mkdir(parents=True, exist_ok=True)
    results: Dict[str, pd.DataFrame] = {}
    statuses = status_report if status_report is not None else {}

    with requests.Session() as session:
        for original_asset in asset_list:
            asset = original_asset.upper().strip()
            cached_file = cache_path / f"{asset}_{interval}_{months}m.csv"
            raw_file = raw_path / f"{asset}_{interval}.csv"
            try:
                if not refresh and cached_file.exists():
                    cached = normalize_ohlcv(pd.read_csv(cached_file))
                    if _cache_is_usable(cached, months, interval, minimum_candles):
                        df = cached
                        source = "cache"
                    else:
                        df = pd.DataFrame()
                        source = "api"
                else:
                    df = pd.DataFrame()
                    source = "api"

                if df.empty:
                    candles = fetch_binance_klines(
                        asset,
                        interval,
                        months,
                        session=session,
                        base_urls=base_urls,
                        timeout=timeout,
                        retries=retries,
                    )
                    df = normalize_ohlcv(pd.DataFrame(candles))
                    if request_delay > 0:
                        time.sleep(request_delay)

                valid, message = validate_data(df, interval, minimum_candles)
                if not valid:
                    statuses[asset] = {
                        "status": "invalid",
                        "candles": len(df),
                        "message": message,
                    }
                    LOGGER.warning("Skipping %s: %s", asset, message)
                    continue

                df.to_csv(cached_file, index=False, date_format="%Y-%m-%d %H:%M:%S")
                df.to_csv(raw_file, index=False, date_format="%Y-%m-%d %H:%M:%S")
                results[asset] = df
                statuses[asset] = {
                    "status": "ok",
                    "candles": len(df),
                    "source": source,
                    "message": message,
                }
            except UnsupportedSymbolError as exc:
                statuses[asset] = {
                    "status": "unsupported",
                    "candles": 0,
                    "message": str(exc),
                }
                LOGGER.warning("Skipping unsupported Binance symbol %s", asset)
            except (BinanceDataError, OSError, ValueError) as exc:
                statuses[asset] = {
                    "status": "error",
                    "candles": 0,
                    "message": str(exc),
                }
                LOGGER.warning("Skipping %s after data error: %s", asset, exc)
    return results
