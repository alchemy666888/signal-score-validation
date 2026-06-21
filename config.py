"""Configuration loading and validation for the signal validator."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, List, Optional, Union


PROJECT_ROOT = Path(__file__).resolve().parent
CONFIG_DIR = PROJECT_ROOT / "config"


def _read_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"Configuration file must contain an object: {path}")
    return data


def validate_config(config: Dict[str, Any]) -> None:
    """Raise ``ValueError`` when required configuration is inconsistent."""
    weights = config["weights"]["signal_score_weights"]
    required_weights = {"trend", "momentum", "volatility", "volume", "regime_fit"}
    if set(weights) != required_weights:
        raise ValueError(f"Signal weights must contain exactly {sorted(required_weights)}")
    if abs(sum(float(value) for value in weights.values()) - 1.0) > 1e-9:
        raise ValueError("Signal score weights must sum to 1.0")
    if any(float(value) < 0 for value in weights.values()):
        raise ValueError("Signal score weights cannot be negative")

    thresholds = config["weights"]["zone_thresholds"]
    prepare_min = int(thresholds["prepare_min"])
    prepare_max = int(thresholds["prepare_max"])
    enter_min = int(thresholds["enter_min"])
    if not (0 <= prepare_min <= prepare_max < enter_min <= 100):
        raise ValueError("Zone thresholds must be ordered within 0-100")

    assets = config["assets"]["assets"]
    if not assets or len(assets) != len(set(assets)):
        raise ValueError("Asset list must be non-empty and contain no duplicates")


def load_config(
    weights_path: Optional[Union[Path, str]] = None,
    assets_path: Optional[Union[Path, str]] = None,
) -> Dict[str, Any]:
    """Load both JSON configuration files and return a validated copy."""
    weights_file = Path(weights_path) if weights_path else CONFIG_DIR / "weights.json"
    assets_file = Path(assets_path) if assets_path else CONFIG_DIR / "assets.json"
    config = {
        "weights": _read_json(weights_file),
        "assets": _read_json(assets_file),
    }
    validate_config(config)
    return config


def load_weights() -> Dict[str, Any]:
    return deepcopy(load_config()["weights"])


def load_assets() -> List[str]:
    return list(load_config()["assets"]["assets"])


def ensure_output_directories(root: Union[Path, str] = PROJECT_ROOT) -> None:
    """Create all runtime output directories."""
    root_path = Path(root)
    for relative in ("data/raw", "data/processed", "data/cache", "reports"):
        (root_path / relative).mkdir(parents=True, exist_ok=True)
