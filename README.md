# Signal Score Validator

A four-phase Python backtest that downloads Binance 4-hour candles, calculates a configurable 0-100 signal score, measures its statistical edge, and simulates a fixed-notional trading account.

The configured list contains 13 requested symbols even though the original specification calls it a 12-asset list. Symbols that Binance Spot does not support are skipped and recorded in `reports/data_validation.csv`.

## Quick start

Python 3.9 or newer is required.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Useful options:

```bash
# Re-download instead of using a current cache
python main.py --refresh

# Run selected symbols or a shorter lookback
python main.py --assets BTCUSDT,ETHUSDT --months 3
```

## Pipeline

1. **Data collection** downloads closed 4-hour Binance Spot candles with pagination, retries, endpoint fallback, caching, and OHLCV validation.
2. **Signal calculation** computes EMA20/50, RSI14, MACD, ADX14, Bollinger Bands, ATR14, volume SMA20, regime, score components, zones, and forward returns.
3. **Statistical analysis** calculates win rates, profit factor, annualized Sharpe ratio, plus per-asset and per-month consistency.
4. **Account simulation** trades only ENTER and PREPARE signals, holds one candle, applies returns to a fixed $50 amount, limits simultaneous positions, and tracks equity and drawdown.

The score is evaluated with the specification's long-only rule: a win is a positive next-4-hour return. Fees and slippage are out of scope.

## Configuration

- `config/weights.json` contains normalized component weights, zone thresholds, strategy/regime matching, account parameters, and validation criteria. Component weights must sum to `1.0`.
- `config/assets.json` contains requested Binance symbols, interval, lookback, API endpoints, and request behavior.

The volume component uses three deterministic tiers because the specification leaves the range from 1× to 2× average volume undefined:

- Above 2× average: full volume points.
- Between 1× and 2×: two-thirds of the available volume points.
- Below average: one-third of the available volume points.

Change `volume_intermediate_fraction` if a different interpretation is desired.

## Outputs

After a successful run:

- `data/raw/*_4h.csv` — validated raw candles.
- `data/processed/*_4h_enriched.csv` — indicators, regimes, score components, zones, and returns.
- `reports/backtest_summary.html` — visual summary and validation checklist.
- `reports/statistics.csv` — zone and overall metrics.
- `reports/statistics_by_asset.csv` and `statistics_by_month.csv` — consistency detail.
- `reports/backtest_trades.csv` — chronological trade log.
- `reports/data_validation.csv` — supported and skipped symbols with reasons.
- `reports/equity_curve.png`, `drawdown_chart.png`, and `monthly_returns.png`.
- `reports/validation_report.txt` — plain-text PASS/FAIL checklist.

## Interpreting results

A software run can complete successfully while the strategy receives a FAIL verdict. That means the historical sample did not meet every configured trading criterion; it is not an exception and the program does not alter results to force a pass.

- Win rate measures the fraction of next-4-hour returns above zero.
- Profit factor is gross positive return divided by absolute gross negative return.
- Sharpe uses a 4% annual risk-free rate and 2,190 four-hour crypto periods per year.
- The account's `$50 risk_per_trade` follows the design formula as fixed notional exposure: `P&L = next return × $50`.

See [RESULTS_INTERPRETATION.md](RESULTS_INTERPRETATION.md) for the full checklist.

## Testing

```bash
pytest -v
pytest --cov=src --cov-report=term-missing
```

Tests use deterministic synthetic candles and do not require network access.

## Troubleshooting

- **All symbols skipped:** check internet access and inspect `reports/data_validation.csv`.
- **HTTP 451 or regional restriction:** the downloader automatically tries Binance's public data API fallback.
- **Unsupported symbols:** traditional assets and tokenized equity-like names may not exist on Binance Spot. They are intentionally not substituted, because substitution would change the experiment.
- **Stale results:** use `python main.py --refresh`.
- **Few candles:** newer listings are accepted only when they meet the configured minimum of 250 valid candles.

This is a research/backtesting tool, not financial advice or a live execution system.
