# SIGNAL SCORE VALIDATION SYSTEM — Requirements

## Project Overview

Build a backtesting and validation framework that tests whether a custom signal score calculation (0-100) can predict profitable price movements across 12 trading assets. The system will validate 4 phases: data collection, signal calculation, statistical analysis, and drawdown modeling.

**Target User:** Algorithmic trader validating a trading signal system before live deployment  
**Success Metric:** Backtest confirms >60% win rate in ENTER zone + Sharpe ratio >0.5  

---

## Functional Requirements

### FR1: Data Collection Phase
- **FR1.1** Fetch 12 months of historical 4H OHLCV candles from Binance Public API for all 12 assets
  - Assets: BTCUSDT, ETHUSDT, HYPEUSDT, ZECUSDT, XAUUSD, CLUSD, EURUSD, NVDAUSDT, MUUSDT, SPCXUSDT, SNDKUSDT, INTCUSDT, MRVLUSDT
  - Exception: If Binance doesn't have SPCX/SNDK/MRVL, use available equity symbols or note as unsupported
- **FR1.2** Store candles in CSV format (date, open, high, low, close, volume)
- **FR1.3** Validate data completeness (no gaps, all 12 assets have ≥250 candles)
- **FR1.4** Calculate technical indicators for every candle:
  - EMA20, EMA50
  - RSI14 (Relative Strength Index, 14-period)
  - MACD(12,26,9) with histogram
  - ADX14 (Average Directional Index)
  - Bollinger Bands (20-period, 2 std dev)
  - ATR14 (Average True Range)
  - Volume SMA20 for comparison
- **FR1.5** Detect regime for each candle (TRENDING_UP, TRENDING_DOWN, RANGING, VOLATILE, MIXED)

### FR2: Signal Calculation Phase
- **FR2.1** For every candle and every asset, calculate composite signal score (0-100):
  - Trend component: 30 points (EMA alignment check)
  - Momentum component: 25 points (RSI + MACD check)
  - Volatility component: 20 points (ADX + Bollinger width check)
  - Volume component: 15 points (volume spike confirmation)
  - Regime fit component: 10 points (strategy-regime alignment)
- **FR2.2** Classify each signal into zones:
  - ENTER zone: score 65-100
  - PREPARE zone: score 50-64
  - NO_TRADE zone: score <50
- **FR2.3** Calculate forward-looking returns:
  - Next 4H return (price at next candle / current price - 1)
  - Next 24H return (price 6 candles ahead / current price - 1)
- **FR2.4** Export results as CSV (date, asset, price, signal_score, zone, next_4h_return, next_24h_return)

### FR3: Statistical Analysis Phase
- **FR3.1** Analyze win rates by zone:
  - Win = next 4H/24H return > 0
  - Calculate: total signals, wins, losses, win rate % for EACH zone
- **FR3.2** Calculate performance metrics:
  - Average win (%) for signals in each zone
  - Average loss (%) for signals in each zone
  - Profit Factor = (sum of wins) / (sum of losses)
  - Sharpe Ratio = (avg return - risk-free rate) / std dev of returns
- **FR3.3** Consistency checks:
  - Same metrics broken down by asset (validate system works across all 12)
  - Same metrics broken down by month (validate system doesn't just work in 1 month)
- **FR3.4** Generate summary statistics:
  - Does ENTER zone outperform PREPARE zone? (validation test)
  - Is NO_TRADE zone near 50% win rate? (indicator of no edge)
  - Overall Sharpe ratio > 0.5? (professional-grade system)
- **FR3.5** Export results as HTML report + CSV summary table

### FR4: Drawdown Analysis Phase
- **FR4.1** Simulate a live trading account:
  - Starting capital: $2,000
  - Risk per signal: $50 (2.5% per trade)
  - Use actual signal scores to simulate entries
  - Follow zones: only trade ENTER/PREPARE, avoid NO_TRADE
- **FR4.2** Track running P&L:
  - Current account balance
  - Daily P&L
  - Weekly P&L
  - Monthly P&L
- **FR4.3** Calculate drawdown metrics:
  - Maximum drawdown (peak to trough)
  - Drawdown duration (days to recover)
  - Consecutive losing trades (longest streak)
- **FR4.4** Generate equity curve visualization (balance over time)
- **FR4.5** Export backtest trade log (entry date, asset, signal score, exit date, P&L, return %)

---

## Validation Checkpoints (Success Criteria)

### Phase 1: Data Collection ✅ PASS if:
- [ ] All 12 assets have ≥250 valid candles
- [ ] No gaps in data (all candles present)
- [ ] Indicators calculated for 100% of candles
- [ ] CSV files created and valid

### Phase 2: Signal Calculation ✅ PASS if:
- [ ] Signal scores calculated for 100% of candles
- [ ] Distribution: ENTER (10-30%), PREPARE (20-40%), NO_TRADE (30-50%)
- [ ] Forward returns calculated correctly
- [ ] No NaN values in final dataset

### Phase 3: Statistical Analysis ✅ PASS if:
- [ ] ENTER zone win rate > 60%
- [ ] PREPARE zone win rate 55-59%
- [ ] NO_TRADE zone win rate ≈ 50% (±5%)
- [ ] Profit Factor > 1.5
- [ ] Sharpe Ratio > 0.5
- [ ] Results consistent across 8+ assets
- [ ] Results consistent across 8+ months

### Phase 4: Drawdown Analysis ✅ PASS if:
- [ ] Max drawdown < 20% of starting capital
- [ ] Longest losing streak < 6 consecutive losses
- [ ] Recovery time after max drawdown < 20 trades
- [ ] Equity curve shows upward trend over 12 months

---

## Non-Functional Requirements

### Performance
- **NFR1.1** Process 12 assets × 250 candles = 3,000 total candles in <5 minutes
- **NFR1.2** Backtest simulation (Phase 4) completes in <10 minutes
- **NFR1.3** Report generation (HTML + CSV) in <1 minute

### Usability
- **NFR2.1** Single command to run all 4 phases end-to-end
- **NFR2.2** Clear console output showing progress (✓/✗ for each checkpoint)
- **NFR2.3** HTML report readable in browser (Firefox, Chrome, Safari)

### Maintainability
- **NFR3.1** Code modular: separate functions for data fetch, indicator calc, signal score, stats, simulation
- **NFR3.2** Signal score weights configurable in a single config file (weights.json)
- **NFR3.3** Easy to swap indicator definitions without rewriting core logic

### Data Handling
- **NFR4.1** Use Binance Public API (no authentication required)
- **NFR4.2** Cache downloaded data locally (don't re-fetch if exists)
- **NFR4.3** Handle missing symbols gracefully (log warning, skip asset)
- **NFR4.4** No rate-limiting issues (use Binance with reasonable delays)

---

## Constraints & Assumptions

### Technical Constraints
- **TC1** Must use Python 3.9+
- **TC2** Dependencies: pandas, numpy, requests, ta (technical analysis library)
- **TC3** Local file storage (CSV + JSON), no database required
- **TC4** Single-threaded execution OK (no parallel processing needed)

### Data Constraints
- **DC1** Binance API historical data limited to ~1000 candles per request (use pagination)
- **DC2** Backfill may take 30-60 seconds for 12 assets (acceptable)
- **DC3** Some symbols may not exist on Binance (gracefully skip)

### Business Assumptions
- **BA1** Risk-free rate = 4% annual (≈ 0.01% per 4H)
- **BA2** Position sizing: $50 risk per trade on $2,000 account
- **BA3** ENTER zone requires >60% win rate to justify trading
- **BA4** System is valid only if consistent across ALL 12 assets (not cherry-picked)

---

## Out of Scope

- ❌ Live trading execution
- ❌ Real money management (paper trading only)
- ❌ Machine learning / optimization of weights
- ❌ Multi-timeframe analysis (4H only)
- ❌ Commission/slippage modeling
- ❌ Sentiment analysis or external data

---

## Deliverables

1. **Python Package** (`signal_validator/`)
   - `fetch_data.py` — Binance data downloader
   - `indicators.py` — Technical indicator calculations
   - `signal_score.py` — Signal scoring logic
   - `backtest.py` — Statistical analysis + drawdown simulation
   - `config.py` — Configurable weights and parameters
   - `main.py` — Orchestrate all 4 phases

2. **Configuration File** (`config/weights.json`)
   - Signal score component weights (adjustable)
   - Asset list
   - Backtesting parameters

3. **Reports** (auto-generated)
   - `backtest_summary.html` — Visual report with charts
   - `backtest_results.csv` — Trade-by-trade log
   - `statistics.csv` — Summary statistics table

4. **Documentation**
   - `README.md` — How to run the system
   - `RESULTS_INTERPRETATION.md` — How to read outputs

---

## Timeline & Effort Estimate

| Phase | Tasks | Hours | Effort |
|-------|-------|-------|--------|
| Design & Setup | Skeleton, config, data structures | 2 | 👤 |
| Phase 1 (Data) | Binance API, download, validation | 4 | 👤👤 |
| Phase 2 (Signals) | Indicator calc, signal scoring | 3 | 👤👤 |
| Phase 3 (Stats) | Analysis functions, report generation | 3 | 👤👤 |
| Phase 4 (Drawdown) | Simulation, equity curve, charts | 3 | 👤👤 |
| Testing & Docs | Validation, edge cases, README | 2 | 👤 |
| **Total** | | **17 hours** | **~3 days** |

