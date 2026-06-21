# Results Interpretation

The final verdict is **PASS only when every configured checkpoint passes**.

## Statistical checkpoints

- ENTER win rate is greater than 60%.
- PREPARE win rate is at least 55% and below 60%.
- NO_TRADE win rate is between 45% and 55%.
- Combined ENTER/PREPARE profit factor is greater than 1.5.
- Combined ENTER/PREPARE annualized Sharpe ratio is greater than 0.5.
- At least eight assets and eight calendar months have 20 or more ENTER samples and an ENTER win rate above 55%.

## Drawdown checkpoints

- Maximum drawdown is below 20%.
- Longest losing streak is below six trades.
- Equity recovers from the maximum drawdown in fewer than 20 completed trades.
- Ending balance is above starting capital.

An unrecovered drawdown fails the recovery checkpoint. Unsupported Binance symbols reduce the available consistency sample and are listed in `reports/data_validation.csv`.

## Important limitations

- The strategy is evaluated long-only, even though full trend points can be awarded for aligned downtrends. This follows the supplied score and win definitions but may reduce measured performance.
- Fees, spread, slippage, funding, liquidity constraints, and taxes are excluded.
- The fixed `$50` amount behaves as notional exposure, not a stop-loss-defined dollar risk.
- Historical success does not establish future profitability.
