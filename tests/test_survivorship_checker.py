import json
import math

import pandas as pd

from src.bias_detection.survivorship_checker import (
    SurvivorshipChecker,
    calculate_survivorship_bias_magnitude,
    force_close_delisted_positions,
    generate_survivorship_report,
    load_delisted_assets,
    mark_delisting,
)


def _delisted_config(tmp_path):
    path = tmp_path / "delisted_assets.json"
    path.write_text(
        json.dumps(
            {
                "delisted_history": [
                    {
                        "symbol": "LUNA",
                        "delisting_date": "2022-06-15",
                        "delisting_price": 1.50,
                        "reason": "collapse",
                        "included_in_backtest": True,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    return path


def test_load_delisted_assets_and_mark_loss(tmp_path):
    assets = load_delisted_assets(_delisted_config(tmp_path))
    assert set(assets) == {"LUNA"}
    event = mark_delisting("luna", "2022-06-15", 1.5, 100)
    assert event["asset"] == "LUNA"
    assert math.isclose(event["pnl_pct"], -0.985)


def test_force_close_position_at_delisting_price(tmp_path):
    assets = load_delisted_assets(_delisted_config(tmp_path))
    trades = pd.DataFrame(
        [
            {
                "asset": "LUNA",
                "entry_date": "2022-06-14",
                "exit_date": "2022-06-20",
                "entry_price": 100.0,
                "exit_price": 80.0,
                "risk_dollars": 50.0,
            },
            {
                "asset": "BTC",
                "entry_date": "2022-06-14",
                "exit_date": "2022-06-20",
                "entry_price": 100.0,
                "exit_price": 110.0,
                "risk_dollars": 50.0,
            },
        ]
    )
    adjusted = force_close_delisted_positions(trades, assets)
    luna = adjusted.loc[adjusted["asset"] == "LUNA"].iloc[0]
    assert luna["exit_price"] == 1.5
    assert bool(luna["forced_exit"])
    assert luna["exit_reason"] == "delisting"
    assert math.isclose(luna["pnl_pct"], -0.985)


def test_bias_magnitude_compares_survivors_with_all_assets(tmp_path):
    assets = load_delisted_assets(_delisted_config(tmp_path))
    trades = pd.DataFrame(
        [
            {"asset": "BTC", "pnl_pct": 0.10},
            {"asset": "ETH", "pnl_pct": 0.05},
            {"asset": "LUNA", "pnl_pct": -0.985, "forced_exit": True},
        ]
    )
    bias = calculate_survivorship_bias_magnitude(trades, assets)
    assert math.isclose(bias, 1 / 3)
    report = generate_survivorship_report(
        trades, assets, assets_tested=["BTC", "ETH", "LUNA"]
    )
    assert math.isclose(report["survivor_win_rate"], 1.0)
    assert math.isclose(report["total_win_rate"], 2 / 3)
    assert report["hidden_delisted_assets"] == []
    assert report["forced_delisting_exits"] == 1


def test_hidden_delisted_asset_fails_report(tmp_path):
    checker = SurvivorshipChecker(
        config_file=_delisted_config(tmp_path),
        assets_tested=["BTC", "ETH"],
        trades=[
            {"asset": "BTC", "pnl_pct": 0.1},
            {"asset": "ETH", "pnl_pct": -0.1},
        ],
    )
    report = checker.report()
    assert report["status"] == "FAIL"
    assert report["hidden_delisted_assets"] == ["LUNA"]
