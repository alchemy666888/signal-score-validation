import math

import pandas as pd

from src.backtest import (
    BacktestAccount,
    analyze_by_zone,
    calculate_drawdown_metrics,
    calculate_sharpe_ratio,
    generate_validation_report,
    run_backtest,
)


def _backtest_frame(asset="TEST"):
    timestamps = pd.date_range("2025-01-01", periods=5, freq="4h")
    prices = [100, 110, 99, 103, 101]
    return pd.DataFrame(
        {
            "timestamp": timestamps[:-1],
            "asset": asset,
            "close": prices[:-1],
            "next_4h_price": prices[1:],
            "signal_score": [80, 70, 55, 40],
            "zone": ["ENTER", "ENTER", "PREPARE", "NO_TRADE"],
            "next_4h_return": [
                prices[index + 1] / prices[index] - 1 for index in range(4)
            ],
        }
    )


def test_account_pnl_calculation():
    account = BacktestAccount(2000, 50)
    index = account.enter_trade("2025-01-01", "TEST", 80, 100)
    trade = account.exit_trade(index, "2025-01-01 04:00", 110)
    assert math.isclose(trade["pnl_dollars"], 5.0)
    assert math.isclose(account.balance, 2005.0)


def test_run_backtest_and_drawdown():
    account = run_backtest(
        {"TEST": _backtest_frame()},
        {"starting_capital": 2000, "risk_per_trade": 50, "max_positions": 1},
    )
    assert len(account.closed_trades) == 3
    metrics = calculate_drawdown_metrics(account)
    assert metrics["total_trades"] == 3
    assert metrics["max_drawdown_pct"] >= 0
    assert metrics["longest_losing_streak"] >= 1


def test_run_backtest_force_closes_at_delisting_price():
    frame = _backtest_frame("LUNA")
    account = run_backtest(
        {"LUNA": frame},
        {"starting_capital": 2000, "risk_per_trade": 50, "max_positions": 1},
        delisted_assets={
            "LUNA": {
                "delisting_date": "2025-01-01 02:00:00",
                "delisting_price": 1.5,
            }
        },
    )
    assert len(account.closed_trades) == 1
    trade = account.closed_trades[0]
    assert trade["exit_price"] == 1.5
    assert trade["exit_reason"] == "delisting"
    assert trade["forced_exit"]
    assert trade["pnl_pct"] < -0.98


def test_zone_analysis_and_sharpe():
    frame = _backtest_frame()
    stats = analyze_by_zone(frame)
    assert stats["ENTER"]["total_signals"] == 2
    assert stats["PREPARE"]["total_signals"] == 1
    assert calculate_sharpe_ratio([0.01, -0.005, 0.02]) != 0


def test_validation_report_formatting():
    report = generate_validation_report(
        {
            "one": {
                "label": "Example",
                "passed": True,
                "actual": 1.2,
                "threshold": "> 1",
            }
        },
        print_report=False,
    )
    assert "[PASS]" in report
    assert "FINAL VERDICT: PASS" in report
