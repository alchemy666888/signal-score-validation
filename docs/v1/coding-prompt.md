You are an expert Python developer building a signal score validation system for trading.

PROJECT OVERVIEW:
I'm building a backtesting system to validate whether a custom trading signal score (0-100) 
can predict profitable price movements. The system has 4 phases:
1. Data Collection: Fetch historical candles from Binance
2. Signal Calculation: Calculate technical indicators + signal scores
3. Statistical Analysis: Win rates, Sharpe ratios, profit factors
4. Drawdown Analysis: Simulate a trading account, track P&L and drawdowns

TECH STACK:
- Python 3.9+
- Libraries: pandas, numpy, requests, ta-lib or pandas-ta
- Data source: Binance Public API (no authentication needed)
- Output: CSV files + HTML reports

DOCUMENTS: 
all in the folder *docs* and includes below 3 markdown files
- requirements.md 
- design.md 
- tasks.md 

PROJECT STRUCTURE:
```
signal_validator/
├── main.py
├── config.py
├── config/
│   ├── weights.json (signal score component weights)
│   └── assets.json (list of 12 trading assets)
├── src/
│   ├── fetch_data.py (Phase 1: download from Binance)
│   ├── indicators.py (Phase 2: technical indicator calculations)
│   ├── signal_score.py (Phase 2: signal scoring logic)
│   ├── regime_detector.py (Phase 2: classify market regime)
│   ├── backtest.py (Phase 3 & 4: analysis + simulation)
│   └── reporter.py (generate HTML/CSV reports)
├── data/
│   ├── raw/ (raw OHLCV from Binance)
│   ├── processed/ (enriched with indicators + scores)
│   └── cache/ (downloaded candles)
├── reports/ (HTML/CSV outputs)
├── tests/ (unit tests)
└── requirements.txt

SIGNAL SCORE FORMULA (0-100):
- Trend component (0-30): Check if price > EMA20 > EMA50
  * 30 points if aligned (uptrend) or all below (downtrend)
  * 15 points if EMA shows trend but price isn't aligned
  * 0 points if no trend alignment
- Momentum component (0-25): Check RSI (40-70 range) + MACD (histogram direction)
  * 25 points if RSI in 40-70 AND MACD histogram > 0
  * 5 points if one condition met
  * 0 points if neither met
- Volatility component (0-20): Check ADX level
  * 20 points if ADX > 30 (strong trend, high volatility)
  * 15 points if 20 < ADX <= 30
  * 10 points if ADX <= 20 (low volatility, ranging)
- Volume component (0-15): Check volume vs 20-period average
  * 15 points if volume > 2x average (spike confirmed)
  * 5 points if volume < average
- Regime fit (0-10): Does the signal strategy match the market regime?
  * 10 points if strategy matches regime
  * 0 points if mismatch

Total = sum of all 5 components (capped at 100)

SIGNAL ZONES:
- ENTER (65-100): Trade this signal
- PREPARE (50-64): Monitor, don't trade yet
- NO_TRADE (<50): Ignore this signal

TECHNICAL INDICATORS NEEDED:
- EMA20, EMA50 (Exponential Moving Averages)
- RSI14 (Relative Strength Index, 14-period)
- MACD(12,26,9): MACD line, signal line, histogram
- ADX14 (Average Directional Index, 14-period)
- Bollinger Bands (20-period, 2 standard deviations)
- ATR14 (Average True Range)
- Volume SMA20 (20-period average volume)

ASSETS TO BACKTEST (12 total):
BTCUSDT, ETHUSDT, HYPEUSDT, ZECUSDT, XAUUSD, CLUSD, EURUSD, 
NVDAUSDT, MUUSDT, SPCXUSDT, SNDKUSDT, INTCUSDT, MRVLUSDT

Note: Use Binance symbol names. If Binance doesn't have some symbols, 
skip them and note in output.

VALIDATION SUCCESS CRITERIA:
✅ PASS if ALL of these are true:
- ENTER zone win rate > 60% (profitable signals)
- PREPARE zone win rate 55-59% (between ENTER and NO_TRADE)
- NO_TRADE zone win rate ≈ 50% (no edge, coin flip)
- Profit Factor > 1.5 (wins outweigh losses by 50%+)
- Sharpe Ratio > 0.5 (risk-adjusted returns are good)
- Results consistent across 8+ assets (not cherry-picked)
- Results consistent across 8+ months (not just lucky period)

BACKTEST SIMULATION RULES:
- Starting capital: $2,000
- Risk per trade: $50 fixed (2.5% per trade)
- Only trade ENTER and PREPARE zones (skip NO_TRADE)
- Exit after 4 hours (next candle) at market price
- Track:
  * Running account balance
  * Maximum drawdown (peak to trough)
  * Consecutive losing trades
  * Win rate during simulation

IMPLEMENTATION PRIORITIES:
1. Start with Phase 1: Data collection (fetch + validate)
2. Then Phase 2: Signal calculation (indicators + scoring)
3. Then Phase 3: Statistical analysis (win rates, Sharpe)
4. Finally Phase 4: Backtest simulation (account P&L)
5. Throughout: Generate reports and validation checks

DELIVERABLES NEEDED:
1. Python package structure (directories + files)
2. Requirements.txt (all dependencies)
3. Configuration files (weights.json, assets.json)
4. Complete implementation of all 4 phases
5. HTML report showing results
6. CSV files with raw data, scores, trades
7. Main.py that runs all phases with one command
8. README.md with usage instructions
9. Unit tests for key functions
10. Clean code with comments

HELP ME WITH:
[CHOOSE ONE OR MORE]
- [ ] Phase 1: Binance data fetcher + validator
- [ ] Phase 2: Technical indicators (EMA, RSI, MACD, ADX, BB, ATR)
- [ ] Phase 2: Signal score calculation + zone classification
- [ ] Phase 3: Statistical analysis (win rates, Sharpe, profit factor)
- [ ] Phase 4: Backtest simulation + drawdown tracking
- [ ] All of the above (full implementation)

CONSTRAINTS:
- No external dependencies on proprietary libraries (only open source)
- No database required (CSV + JSON only)
- Single-threaded is OK (no parallel processing needed)
- Should run in <30 seconds total for full backtest
- Code should be clean, commented, and maintainable

EXPECTED OUTPUT:
- Ready-to-run Python code
- Can run `python main.py` and get complete results
- HTML report in reports/ folder
- CSV files with raw data and results
- Clear console output showing progress and validation

Let me know when you're ready, and I'll provide the detailed specifications 
(requirements.md, design.md, tasks.md) for reference.
```

---

## Alternative Shorter Prompt (If You Want a Specific Task)

If you want to request help with just ONE phase, use this template:

```
I'm building a trading signal validator in Python. I need help with [PHASE NAME].

PHASE: [Choose one]
1. Data Collection - Fetch 12 months of 4H OHLCV candles from Binance API
2. Signal Calculation - Calculate technical indicators + signal scores (0-100)
3. Statistical Analysis - Compute win rates, Sharpe ratios, profit factors
4. Backtest Simulation - Simulate trading account with position tracking

For [PHASE NAME], I need:
[List specific functions needed from design.md or tasks.md]

Key details:
- Assets: BTCUSDT, ETHUSDT, HYPEUSDT, ZECUSDT, XAUUSD, CLUSD, EURUSD, NVDAUSDT, MUUSDT, SPCXUSDT, SNDKUSDT, INTCUSDT, MRVLUSDT
- Timeframe: 4H candles, 12 months of data
- Signal zones: ENTER (65-100), PREPARE (50-64), NO_TRADE (<50)
- Libraries: pandas, numpy, requests, ta-lib

Success looks like:
[List acceptance criteria from tasks.md for that phase]

Can you implement [PHASE NAME]?
```

---

## How to Use With Claude Code / Codex

### Option 1: Copy Full Prompt
1. Copy the full prompt above
2. Open Claude Code or ChatGPT
3. Paste the prompt
4. Say: "Start with Phase 1: Data Collection. Implement the fetch_data.py module."

### Option 2: Task-by-Task Approach
1. Read tasks.md
2. For each task, ask the AI: "Implement Task [X.Y]: [Task Name]"
3. Share the requirements and acceptance criteria
4. Let AI build it incrementally

### Option 3: Provide Spec Documents
1. Share requirements.md, design.md, tasks.md with the AI
2. Say: "Use these specs to implement the signal validator"
3. Let AI build the full system

---

## Tips for Best Results

1. **Be specific about errors**: If something doesn't work, share the error message
2. **Provide test cases**: Share example data so AI can verify correctness
3. **Ask for validation**: After implementation, ask "Can you test this with [example data]?"
4. **Request refactoring**: If code works but is unclear, ask "Can you refactor this with better comments?"
5. **Check the specs**: If AI produces something different, reference the design.md specs

---

## Common Questions to Ask the AI

- "Can you add error handling for [specific error]?"
- "Can you optimize this to run faster?"
- "Can you add logging to see what's happening?"
- "Can you write unit tests for this module?"
- "Can you explain what this code does?"
- "Can you make this configurable via JSON?"
- "Can you generate a chart for this data?"
- "Does this match the design spec in design.md?"

---

## Files to Reference

When you share this with an AI assistant, include:
- **requirements.md** — What the system needs to do
- **design.md** — How it's designed technically
- **tasks.md** — Specific implementation tasks with acceptance criteria

The AI can use these to understand context and verify its work against the spec.

---

## Quick Start Command

Once the system is built, run it with:

```bash
# Install dependencies
pip install -r requirements.txt

# Run all 4 phases end-to-end
python main.py

# Check results
open reports/backtest_summary.html
```

---

## What Success Looks Like

After implementation, you should see:

1. **Console Output:**
```
═══════════════════════════════════════════════════
  SIGNAL SCORE VALIDATOR v1.0
═══════════════════════════════════════════════════

PHASE 1: DATA COLLECTION
  ✓ Fetching BTCUSDT...     1009 candles
  ✓ Fetching ETHUSDT...     1002 candles
  ...
  ✓ All data validated

PHASE 2: SIGNAL CALCULATION
  ✓ Calculating indicators...
  ✓ Computing signal scores...
  ✓ Exporting enriched data...

PHASE 3: STATISTICAL ANALYSIS
  Zone Performance:
    ENTER:     68.2% win rate ✓
    PREPARE:   57.1% win rate ✓
    NO_TRADE:  50.8% win rate ✓

  Metrics:
    Profit Factor:  1.82 ✓
    Sharpe Ratio:   0.68 ✓

PHASE 4: BACKTEST SIMULATION
  Account: $2,000 → $3,421 (+70.5%)
  Max Drawdown: -12.3% ✓
  Longest Losing Streak: 4 trades ✓

═══════════════════════════════════════════════════
FINAL VERDICT: ✅ SYSTEM PASSES VALIDATION
═══════════════════════════════════════════════════

Reports saved to reports/
```

2. **Files Generated:**
- `reports/backtest_summary.html` (visual report)
- `reports/statistics.csv` (metrics table)
- `reports/backtest_trades.csv` (all trades logged)
- `data/processed/*_enriched.csv` (indicators + scores)

3. **Validation:**
- ENTER zone >60% win rate ✅
- Consistent across assets ✅
- Sharpe > 0.5 ✅
- System ready for paper trading ✅

---

## Next Steps After Validation

If the system PASSES validation:
→ Ready for paper trading (simulate real trades without real money)
→ Can adjust weights in config/weights.json and re-test
→ Can add more assets or longer history

If the system FAILS validation:
→ Adjust signal score weights in config/weights.json
→ Add more filtering conditions
→ Analyze why specific assets underperform
→ Iterate and re-test

---

## Questions?

If you hit issues during development:
1. Check the error message
2. Reference design.md for technical details
3. Check tasks.md for acceptance criteria
4. Ask the AI to debug or refactor



