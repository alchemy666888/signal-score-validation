## Master Prompt: Add Bias Detection to Signal Validator

```
CONTEXT:
I'm building a backtesting system that validates a trading signal score (0-100).
You already helped me with Phase 1-4 (data collection, signal calculation, analysis, 
drawdown simulation).

NOW: I need to add BIAS DETECTION to make sure backtest results are actually trustworthy.

Most backtests fail in live trading because they have hidden biases:
1. Look-ahead bias (using future data accidentally)
2. Survivorship bias (only testing winners)
3. Overfitting (memorized history, can't predict future)
4. Data snooping (tested 1,000 variations, kept the lucky one)
5. Ignoring costs (0.5% slippage, commissions, spreads eat profits)
6. Only testing bull markets (fails when bear market hits)
7. Market gaps (weekend gaps not accounted for)
8. Insufficient statistics (too few trades to trust)

WHAT I NEED:
Add 8 new modules to detect and prevent each of these biases.

SPEC-DRIVEN DEVELOPMENT DOCS:
```
All 3 markdown files are in the folder *docs/v2*
- docs/v2/backtest-risks-requirements.md
- docs/v2/backtest-risks-design.md
- docs/v2/backtest-risks-tasks.md
```

MODULES TO CREATE:
```
src/bias_detection/
├── look_ahead_checker.py       # Verify no future data used
├── survivorship_checker.py     # Include delisted assets
├── overfit_detector.py         # Train/Val/OOS splitting
├── snooping_detector.py        # Parameter lock + stats
├── cost_model.py               # Apply realistic costs
├── regime_analyzer.py          # Test bull/bear/sideways
├── gap_handler.py              # Account for market gaps
└── stat_validator.py           # Confidence intervals, p-values
```

CONFIGURATION FILES:
```
config/
├── costs.json                  # Slippage, commission rates per asset
├── slippage.json               # Asset-specific liquidity costs
├── delisted_assets.json        # Assets that delisted during backtest
└── regime_periods.json         # Date ranges for bull/bear/crash periods
```

KEY REQUIREMENTS:

1. LOOK-AHEAD BIAS DETECTION:
   - Verify all signal data is from BEFORE signal time
   - Check that high/low prices aren't used before candle closes
   - Log audit trail showing when data was used
   - Report: "✓ 1,200 signals analyzed, 0 violations found"

2. SURVIVORSHIP BIAS DETECTION:
   - Track assets that delisted/crashed during backtest period
   - Close positions at delisting price (don't hide them)
   - Calculate bias magnitude: (survivor win rate - total win rate)
   - Report: "Bias +8% (results 8% better than reality)"

3. OVERFITTING DETECTION:
   - Split data chronologically: 50% train, 25% validation, 25% OOS
   - Run backtest on all 3 splits separately
   - Compare results: should be within 10% of each other
   - Test parameter sensitivity: does ±10% change break system?
   - Report: "OOS results 60% vs Train 65%, degradation -5% ✓"

4. DATA SNOOPING PREVENTION:
   - Lock parameters BEFORE backtest (timestamp them)
   - Only run ONE backtest (don't try 1,000 variations)
   - Apply Bonferroni correction for multiple asset testing
   - Calculate p-value: probability results are due to luck
   - Report: "P-value 0.003, statistically significant ✓"

5. COST MODELING:
   - Slippage: 0.02-0.5% depending on liquidity
   - Commissions: 0.01-0.16% per exchange
   - Spread: 0.02-0.10% bid-ask gap
   - Apply to EVERY trade entry and exit
   - Show impact: "Profit +12% before costs → +8% after costs"

6. REGIME ANALYSIS:
   - Classify each period as: BULL, BEAR, SIDEWAYS, CRASH
   - Run backtest separately for each regime
   - System must work on ALL regimes (not just bull)
   - Report: "Bull 67%, Bear 55%, Sideways 58% (robust ✓)"

7. MARKET GAP HANDLING:
   - Detect price gaps > 2% between consecutive candles
   - If trade exits Friday, adjust for Monday open price
   - Log gap impact: "45 gaps detected, -0.5% total impact"

8. STATISTICAL VALIDATION:
   - Minimum sample size: 100+ trades required
   - Calculate 95% confidence intervals on win rate
   - Run binomial test: "Is this real skill or just luck?"
   - Report: "61% win rate ± 5% (p-value 0.003, significant)"

CONFIGURATION DATA I'LL PROVIDE:
- Slippage rates per asset type
- Delisted assets & delisting dates
- Bull/bear market date ranges
- Commission rates by exchange

INTEGRATION POINTS:
These modules integrate into main backtest:
- B1 (look-ahead): Runs after signal calculation
- B2 (survivorship): Runs on data loading
- B3 (overfitting): Runs after backtest, compares splits
- B4 (snooping): Verifies parameters locked
- B5 (costs): Runs after backtest, reduces P&L
- B6 (regime): Runs after backtest, filters by regime
- B7 (gaps): Runs during data loading
- B8 (stats): Runs after backtest, calculates intervals

OUTPUTS NEEDED:
1. `bias_analysis_report.html` - All 8 bias checks with pass/fail
2. `robustness_report.csv` - Parameter sensitivity, regime breakdown
3. `risk_disclosure.txt` - Assumptions, limitations, worst-case
4. `confidence_analysis.csv` - Win rate with confidence intervals

SUCCESS CRITERIA:
✅ All 8 bias types detected and reported
✅ Pass/fail verdict on each
✅ Overall system either "TRUSTWORTHY" or "NEEDS REDESIGN"
✅ Realistic profit expectations (costs included)
✅ Works across bull/bear/sideways markets
✅ Statistically significant results (p < 0.05)
✅ Out-of-sample degradation < 10%

RED FLAGS (System fails if any present):
❌ OOS results >20% worse than validation (overfit)
❌ Profit drops >50% after costs (unrealistic)
❌ Only works in 1 market regime (fragile)
❌ <100 total trades generated (insufficient sample)
❌ P-value > 0.10 (not statistically significant)
❌ Look-ahead bias detected
❌ Delisted assets hidden
❌ Parameters adjusted after seeing results

Help me implement all 8 modules + generate comprehensive bias reports.

Start with looking-ahead bias detection and survivorship bias. 
Then I'll ask you for overfitting, data snooping, costs, etc.
```

---

## Quick Task-by-Task Prompts

If you want to request specific modules one at a time:

### Module 1: Look-Ahead Bias Checker

```
I need a look-ahead bias detector for my backtesting system.

File: src/bias_detection/look_ahead_checker.py

Purpose: Verify that signal calculations don't use future data.

Key functions:
1. validate_candle_closure_time(timestamp) 
   - Check signal only triggers at 4H boundaries (00:00, 04:00, 08:00, etc)
   - Return (is_valid, error_msg)

2. validate_data_timestamp(signal_time, data_dict)
   - Check all data in data_dict has timestamp <= signal_time
   - Return (is_valid, violations_list)

3. audit_trail_log(signal_id, signal_time, data_used)
   - Log exact timestamps of all data used
   - For spot-checking accuracy

4. generate_look_ahead_report(all_signals)
   - Analyze all signals
   - Return report: "1,200 signals analyzed, 0 violations, 100% clean"

Test case:
- Signal at 16:00 using data from 20:00 → should FAIL
- Signal at 16:00 using data from 16:00 → should PASS

Can you implement this module?
```

### Module 2: Survivorship Bias Checker

```
I need a survivorship bias detector.

File: src/bias_detection/survivorship_checker.py
Config: config/delisted_assets.json

Purpose: Include delisted/crashed assets to avoid inflated win rates.

Config file format:
{
  "delisted_history": [
    {
      "symbol": "LUNA",
      "delisting_date": "2022-06-15",
      "delisting_price": 1.50,
      "reason": "collapse",
      "included_in_backtest": true
    }
  ]
}

Key functions:
1. load_delisted_assets(config_file)
   - Load delisted assets from JSON
   - Return dict of {symbol: delisting_info}

2. mark_delisting(asset, delisting_date, delisting_price, entry_price)
   - Record that position was force-closed at delisting price
   - Calculate loss (usually -100% or actual delisting price)

3. calculate_survivorship_bias_magnitude()
   - Compare: win rate with survivors only vs. with all assets
   - Return: bias magnitude (e.g., +8%)

4. generate_survivorship_report()
   - Assets tested: 50
   - Still trading: 35
   - Delisted: 15
   - Bias magnitude: +8%
   - Recommendation: Results may be inflated by 8%

Can you implement this module?
```

### Module 3: Overfitting Detector

```
I need an overfitting detector with train/val/OOS splitting.

File: src/bias_detection/overfit_detector.py

Purpose: Check if system memorized data vs. learned real patterns.

Key functions:
1. split_data(df, splits={'train': 0.50, 'val': 0.25, 'oos': 0.25})
   - Split chronologically (important!)
   - Return dict: {'train': df1, 'val': df2, 'oos': df3}

2. backtest_on_all_splits(signal_scorer, splits)
   - Run backtest on each split
   - Return {split_name: backtest_results}

3. detect_overfitting(results, tolerance=0.10)
   - Check degradation from train → val → OOS
   - If all within 10% of each other: not overfit
   - Return (is_overfit, degradation_pct)

4. test_parameter_sensitivity(base_param, variations=[-0.20, -0.10, 0, 0.10, 0.20])
   - Test parameter at different values
   - Example: RSI threshold 40-70, test at 32-80, 36-75, 40-70, 44-65, 48-60
   - Return dict of results at each variation

5. sensitivity_score(results)
   - Rate robustness 0-1.0
   - Calculate: % of variations that keep results within ±10%
   - Return (robustness_score, interpretation)

Test case:
- Train 65%, Val 62%, OOS 60% → degradation -5%, NOT overfit ✓
- Train 70%, Val 55%, OOS 40% → degradation -25%, IS overfit ✗

Can you implement this module?
```

### Module 4: Cost Model

```
I need a realistic cost model for trading.

File: src/bias_detection/cost_model.py
Config: config/costs.json

Purpose: Apply realistic slippage, commissions, spreads to all trades.

Config format:
{
  "slippage": {
    "high_liquidity": 0.02,
    "medium_liquidity": 0.10,
    "low_liquidity": 0.50
  },
  "commissions": {
    "binance": 0.001,
    "maker": 0.001,
    "taker": 0.005
  },
  "spreads": {
    "default": 0.05
  }
}

Key functions:
1. calculate_round_trip_cost(asset, liquidity_level='medium')
   - Return cost as % for entry + exit
   - Example: high liquidity = 0.004 (0.4% round-trip)
   - Entry: slippage + commission + spread
   - Exit: same
   - Total: entry + exit

2. apply_costs_to_trades(trades_df)
   - Add columns: round_trip_cost, pnl_before_costs, pnl_after_costs
   - pnl_after_costs = pnl_before_costs - round_trip_cost
   - Return modified DataFrame

3. cost_impact_analysis(backtest_results_before, backtest_results_after)
   - Compare profit before and after costs
   - Return: "Profit +12% → +8% (33% reduction)"

Test case:
- Trade profit +1.5%, cost 0.5% → after cost +1.0% ✓
- System profit +12%, total cost ~0.6% round-trip → +8% final ✓

Can you implement this module?
```

---

## Red Flags in the Bias Analysis

Use this checklist to verify your implementation catches bias:

**Look-Ahead Bias Detection:**
- [ ] Rejects if signal uses data after signal time
- [ ] Allows if signal uses data before signal time
- [ ] Logs timestamp of each check

**Survivorship Bias Detection:**
- [ ] Includes delisted assets
- [ ] Closes position at delisting price
- [ ] Calculates bias magnitude correctly
- [ ] Recommends reality check if bias >10%

**Overfitting Detection:**
- [ ] Splits data chronologically (not randomly!)
- [ ] OOS results match validation results
- [ ] Reports degradation
- [ ] Tests parameter sensitivity
- [ ] Rejects if OOS >20% worse than train

**Cost Modeling:**
- [ ] Applies slippage per liquidity
- [ ] Includes commissions
- [ ] Includes spreads
- [ ] Shows before/after profit comparison
- [ ] Reduces backtest results realistically

**Regime Analysis:**
- [ ] Detects all 4 regimes (bull/bear/sideways/crash)
- [ ] Tests system on each regime separately
- [ ] Shows results broken down by regime
- [ ] Rejects if system only works in 1 regime

**Statistical Validation:**
- [ ] Checks minimum 100 trades
- [ ] Calculates confidence intervals
- [ ] Runs p-value test
- [ ] Reports significance level
- [ ] Recommends if result is luck vs skill

---

## Expected Output

After all 8 modules implemented, running the system should produce:

```
═══════════════════════════════════════════════════════════════
                COMPREHENSIVE BIAS ANALYSIS REPORT
═══════════════════════════════════════════════════════════════

1. LOOK-AHEAD BIAS:           ✓ PASS (no violations)
2. SURVIVORSHIP BIAS:         ⚠ WARNING (+8% bias)
3. OVERFITTING:               ✓ PASS (OOS -5% vs train)
4. DATA SNOOPING:             ✓ PASS (parameters locked)
5. COST IMPACT:               ✓ INCLUDED (profit -33%)
6. REGIME ROBUSTNESS:         ✓ PASS (works all regimes)
7. MARKET GAPS:               ✓ HANDLED (-0.5% impact)
8. STATISTICAL SIGNIFICANCE:  ✓ PASS (p-value 0.003)

═══════════════════════════════════════════════════════════════
OVERALL VERDICT: ✓ BACKTEST RESULTS ARE TRUSTWORTHY

Realistic expectations:
  Backtest shows:  +12% profit, 61% win rate
  After bias adj:  +8% profit, 58% win rate
  
Confidence: High (results passed all 8 bias checks)
Recommendation: Ready for paper trading validation
═══════════════════════════════════════════════════════════════
```

---

## Next Steps After Implementation

1. **Verify:** Does the system correctly detect biases?
   - Feed it bad data (with look-ahead bias) → should fail
   - Feed it good data → should pass

2. **Test:** Run on your 12-month backtest
   - Generate full bias analysis report
   - Review all 8 checks
   - Adjust expectations based on findings

3. **Validate:** Use results to guide live trading
   - Expect 25-50% of backtest profits (conservative)
   - Monitor: if live results match bias-adjusted expectations, system is working
   - If live results miss expectations, revisit design

4. **Document:** Record all assumptions and limitations
   - In risk_disclosure.txt
   - Share with anyone using the system
