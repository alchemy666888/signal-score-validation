# BACKTESTING RISK MITIGATION — Requirements

## Executive Summary

Most backtests fail in live trading because they suffer from **systematic biases** that make historical performance look better than it actually is. This document specifies how to detect, prevent, and validate against these biases.

**Goal:** Build a backtesting system that produces **results you can actually trust** for live trading.

---

## PART 1: UNDERSTANDING THE RISKS

### Why Backtests Fail in Live Trading

**The Sad Truth:**
- 90% of backtests that show 60%+ win rates **FAIL in live trading**
- Average trader loses 80% of backtest gains when trading live
- Most systems are **overfitted** to historical data

**Why?**
- Look-ahead bias (using future data by accident)
- Survivorship bias (testing only winners)
- Data snooping (testing until something works)
- Overfitting (memorized history, can't predict future)
- Ignoring costs (slippage, commissions, spreads)
- Cherry-picking (only good time periods)

### The 12 Most Dangerous Backtesting Sins

| # | Sin | What It Is | Real Example | Impact |
|---|-----|-----------|--------------|--------|
| 1 | **Look-Ahead Bias** | Using future data in past decisions | Using 4H candle HIGH before 4H is closed | Trades that shouldn't exist → +50% fake profit |
| 2 | **Survivorship Bias** | Only testing assets that survived | Backtest delisted stocks that are winners | Ignores crashed assets → +30% fake profit |
| 3 | **Overfitting** | Memorizing data instead of learning patterns | Weights optimized to exact 12-month period | Live trading: -70% vs backtest |
| 4 | **Data Snooping** | Testing 1,000 ideas until one works | Try RSI periods 5-50, keep best 14 | 99% of results are statistical noise |
| 5 | **Liquidity Ignored** | Trading illiquid assets | Backtest assumes exit at close price | Live: can't exit at that price → slippage |
| 6 | **Costs Ignored** | No commissions, slippage, spreads | Assumes frictionless trading | Costs eat 20-40% of backtest profits |
| 7 | **Regime Bias** | Testing only one market type | Only bull markets (2009-2021) | Fails in 2022 bear market |
| 8 | **Cherry-Picking** | Only testing profitable periods | Ignore 2008, 2020 crashes | System fails in actual crashes |
| 9 | **Parameter Sensitivity** | Tweaking one number changes everything | Move RSI threshold 2 points = 50% difference | Fragile system, breaks easily |
| 10 | **In-Sample Only** | Using same data to build AND test | Train on 2024, test on 2024 data | Doesn't prove it works on 2025 |
| 11 | **Insufficient History** | Only 6 months of data | Backtests on bull market only | Misses 1-in-10-year crash events |
| 12 | **Market Gap Errors** | Trading through gaps/weekends | Exit trade on Friday close, entry on Monday open | Missing 12-18% gap movements |

---

## PART 2: ANTI-BIAS REQUIREMENTS

### FR1: Look-Ahead Bias Prevention

**FR1.1** Strict Data Timing
- [ ] **Requirement:** Calculate signal score using ONLY data available at signal time
- [ ] **Detail:** If signal triggers at 4H close, use only data up to that 4H
- [ ] **Do NOT:** Use high/low from current candle before close, use next candle data, use future closes
- [ ] **Verification:** Log exact timestamp of signal vs timestamp of data used
- [ ] **Test Case:** Signal at 2025-06-20 16:00. Check that high/low from 2025-06-20 20:00 is NOT used

**FR1.2** Candle Closure Enforcement
- [ ] **Requirement:** Only trade decisions at complete 4H candle close
- [ ] **Detail:** Signal calculated at 00:00, 04:00, 08:00, 12:00, 16:00, 20:00 UTC only
- [ ] **Do NOT:** Use mid-candle data, highest point in candle before close
- [ ] **Implementation:** For each candle, wait until next candle opens before using previous candle's data

**FR1.3** Forward Data Validation
- [ ] **Requirement:** Track and report any forward-looking data usage
- [ ] **Detail:** Automated check: "Is this data from before or after signal time?"
- [ ] **Alert:** Flag if any signal uses data from after signal timestamp
- [ ] **Report:** Backtesting report shows % of signals that pass timing validation

---

### FR2: Survivorship Bias Prevention

**FR2.1** Include Delisted Assets
- [ ] **Requirement:** Include assets that were delisted, crashed, or removed from exchange
- [ ] **Detail:** For backtest period:
  - Get list of ALL assets that EVER existed (not just current ones)
  - Include assets delisted mid-period
  - Show impact of trading dead assets
- [ ] **Example:** 
  - 2018: Backtest 50 altcoins
  - 30 crashed to $0 by 2023
  - Test what happens if you hold them (spoiler: -100%)
  - System should show you traded losers, not hide them

**FR2.2** Dead/Delisted Asset Handling
- [ ] **Requirement:** Track when assets were delisted and handle gracefully
- [ ] **Detail:**
  - If asset delists mid-backtest, close position at delisting price (not backtest assumption)
  - Record this as loss
  - Show in final report: "3 positions closed due to delisting"
- [ ] **Do NOT:** Just skip delisted assets or pretend they didn't happen

**FR2.3** Survivorship Bias Report
- [ ] **Requirement:** Generate explicit bias report
- [ ] **Output:** 
  ```
  Survivorship Bias Analysis:
  ───────────────────────────
  Assets tested: 50 total
  Still trading: 35 (70%)
  Delisted/Crashed: 15 (30%)
  
  If you only test 35 survivors:
  - Win rate: 67% (biased HIGH)
  - Actual win rate (including crashed): 52%
  - Bias magnitude: +15% (SIGNIFICANT)
  ```

---

### FR3: Overfitting Prevention

**FR3.1** Out-of-Sample Testing
- [ ] **Requirement:** Test system on data it has NEVER seen
- [ ] **Detail:**
  - Split data into 3 parts:
    - **Training (50%):** 2023-2024, use to design signal
    - **Validation (25%):** 2024-2025, test if training works
    - **Out-of-Sample (25%):** 2025 (newest data), final proof
  - System must show results for ALL 3 periods separately
  - Out-of-sample results should match validation results
- [ ] **Acceptance:** If out-of-sample dramatically worse than validation, system is overfit
- [ ] **Example:**
  ```
  Training results:    68% win rate
  Validation results:  61% win rate (OK, some degradation)
  Out-of-Sample:       51% win rate ❌ OVERFIT! (Too much degradation)
  ```

**FR3.2** Parameter Sensitivity Testing
- [ ] **Requirement:** Test if small changes break the system
- [ ] **Detail:** For each adjustable parameter (RSI threshold, EMA periods, ADX level):
  - Backtest with parameter at nominal value
  - Test at ±5%, ±10%, ±20% variation
  - Show if results change dramatically
- [ ] **Acceptance:** Good system = results stay within 10% across reasonable parameter ranges
- [ ] **Example:**
  ```
  RSI threshold: 40-70 (current)
  - At 40-70:  61% win rate
  - At 38-72:  59% win rate (OK, only -2%)
  - At 35-75:  48% win rate ❌ TOO SENSITIVE (not robust)
  ```

**FR3.3** Robustness Across Regimes
- [ ] **Requirement:** Test on bull, bear, AND sideways markets
- [ ] **Detail:** 
  - Identify periods with each regime type
  - Backtest on each separately
  - System should work on all 3, not just one
- [ ] **Acceptance:**
  ```
  Bull market (2020-2021):  68% win rate ✓
  Bear market (2022):        55% win rate ✓
  Sideways (2023-2024):      58% win rate ✓
  Overall:                   61% average ✓
  
  If system only works in bull: REJECT ❌
  ```

---

### FR4: Data Snooping Prevention

**FR4.1** Pre-Registered Parameters
- [ ] **Requirement:** Lock down signal formula BEFORE backtesting
- [ ] **Detail:**
  - Document signal weights in `config/weights.json`
  - Sign off: "These are MY final parameters"
  - Do NOT change after seeing results
  - If you change weights: must re-test on fresh out-of-sample data
- [ ] **Report:** Show audit trail:
  ```
  Parameters locked: 2025-01-15 at 14:23 UTC
  Backtest run: 2025-01-15 at 14:25 UTC
  No parameter changes detected: ✓
  ```

**FR4.2** Single-Test Discipline
- [ ] **Requirement:** One backtest, one result (no cherry-picking variations)
- [ ] **Detail:**
  - Run backtest ONCE
  - Accept the result (good or bad)
  - Do NOT run 100 times and pick the best result
  - If result is bad, redesign THEN re-test on fresh data
- [ ] **Enforcement:** System logs each backtest run with timestamp, prevents retroactive changes

**FR4.3** Bonferroni Correction
- [ ] **Requirement:** Statistically correct for multiple testing
- [ ] **Detail:** 
  - If testing 12 assets, apply multiple comparison correction
  - If you see 1 asset with 70% win rate by luck, correction accounts for this
  - Show "p-value" (probability result is just luck)
- [ ] **Acceptance:** 
  - p-value < 0.05 = statistically significant (not luck)
  - p-value > 0.05 = could be luck (REJECT)

---

### FR5: Cost & Slippage Inclusion

**FR5.1** Realistic Trading Costs
- [ ] **Requirement:** Include ALL costs in P&L calculation
- [ ] **Detail:**
  ```
  Entry cost:
    - Maker fee: 0.01% (varies by exchange)
    - Taker fee: 0.05%
    - Slippage: 0.10% (price moves away from you)
    - Spread: 0.05% (bid-ask gap)
  
  Exit cost:
    - Same as entry
  
  Total round-trip: ~0.40-0.50% per trade
  ```
- [ ] **Example:**
  ```
  Backtest without costs: 61% win rate, +12% profit
  Backtest WITH costs:    58% win rate, +8% profit (-33% reduction)
  ```
- [ ] **Do NOT:** Assume frictionless trading

**FR5.2** Asset-Specific Slippage
- [ ] **Requirement:** Use realistic slippage per asset
- [ ] **Detail:**
  - BTC (very liquid): 0.02% slippage
  - Altcoins (moderate): 0.10-0.30% slippage
  - Small caps (illiquid): 0.50-2.00% slippage
  - Adjust per asset traded
- [ ] **Implementation:** Store slippage rates in `config/slippage.json`

**FR5.3** Liquidity Checks
- [ ] **Requirement:** Only trade if sufficient liquidity exists
- [ ] **Detail:**
  - Check: "Can we actually exit this position at backtest price?"
  - If volume < needed amount to exit, reduce position size or skip trade
  - Log: "Skipped trade on SPCX (volume insufficient)"
- [ ] **Acceptance:** Report shows % of trades skipped due to liquidity

---

### FR6: Market Regime Testing

**FR6.1** Multi-Regime Backtest
- [ ] **Requirement:** Test on bull, bear, sideways, AND crash periods
- [ ] **Detail:** 
  - 2020: Bull market (test works here?)
  - 2021: Bull continued (test works here?)
  - 2022: Bear market (test works here?)
  - 2023: Sideways (test works here?)
  - 2024: Mixed (test works here?)
  - Report results for EACH period separately
- [ ] **Acceptance:** Win rates within 10% across all regimes

**FR6.2** Crash Period Testing
- [ ] **Requirement:** Specifically test on market crash periods
- [ ] **Detail:**
  - Identify: 2008 crash, 2020 COVID crash, 2022 crypto crash
  - Backtest system during these periods
  - Show P&L during crashes (most important!)
- [ ] **Acceptance:** 
  - System should NOT lose >20% during crash
  - If system loses -50% in 2008 crash: REJECT ❌

**FR6.3** Regime Detection in Report
- [ ] **Requirement:** Label which periods were bull/bear/sideways
- [ ] **Output:**
  ```
  Period         | Regime    | Win Rate | Max DD | Sharpe
  ──────────────────────────────────────────────────────
  2020-2021     | BULL      | 65%      | -8%   | 0.82
  2022          | BEAR      | 54%      | -15%  | 0.41
  2023-2024     | SIDEWAYS  | 59%      | -12%  | 0.55
  2024-2025     | MIXED     | 58%      | -14%  | 0.52
  ──────────────────────────────────────────────────────
  Overall       | -         | 59%      | -15%  | 0.57
  ```

---

### FR7: Data Quality & Gaps

**FR7.1** Market Gap Handling
- [ ] **Requirement:** Account for weekend/holiday gaps in crypto
- [ ] **Detail:**
  - Crypto trades 24/7 but prices gap at US market open
  - Log any price gaps > 5%
  - If backtest assumes exit Friday close, entry Monday open: account for gap
  - Show: "Gap impact: -2.3% on average"
- [ ] **Do NOT:** Ignore gaps, assume smooth price action

**FR7.2** Data Completeness Validation
- [ ] **Requirement:** Verify 100% of expected candles are present
- [ ] **Detail:**
  - For 12 months of 4H data: expect 2,190 candles
  - Check: All present? No gaps? No duplicates?
  - Report: "✓ BTCUSDT: 2,190/2,190 candles (100%)"
  - Report: "✗ SPCX: 1,847/2,190 candles (84%) — INCOMPLETE DATA"
- [ ] **Enforcement:** Reject backtest if any asset <95% complete

**FR7.3** Data Source Validation**
- [ ] **Requirement:** Verify data comes from reliable source
- [ ] **Detail:**
  - Use only official exchange APIs (Binance, etc.)
  - Log data source for each asset
  - Check for: extreme outliers, impossible prices
  - Flag suspicious data (e.g., 50% price move in 4H on normal day)
- [ ] **Report:** Show data quality score per asset

---

### FR8: Position Sizing Validation

**FR8.1** Fixed vs Variable Position Sizing
- [ ] **Requirement:** Test with FIXED position size only (no optimization)
- [ ] **Detail:**
  - Fixed: Always risk $50 per trade (simple, realistic)
  - Do NOT use: Variable sizing based on ATR/volatility (over-optimized)
  - Do NOT use: Kelly criterion (math-based sizing that doesn't survive live)
- [ ] **Reason:** Fixed sizing survives live trading better than optimized

**FR8.2** Margin Validation**
- [ ] **Requirement:** Enforce margin/leverage limits from live account
- [ ] **Detail:**
  - Max simultaneous positions: 4
  - Max total margin used: 30% of account
  - Max position size: 5% of account per trade
  - Backtest must STOP if these are violated
- [ ] **Report:** Show margin utilization chart
- [ ] **Acceptance:** Never exceed limits, backtest invalid if you do

**FR8.3** Drawdown Limits**
- [ ] **Requirement:** Account for daily/weekly loss limits from live rules
- [ ] **Detail:**
  - Daily loss limit: $60 (3% of $2k)
  - Weekly loss limit: $120 (6% of $2k)
  - If hit: stop trading for day/week in backtest
  - Report: "Daily limit hit 23 times" (this is data!)
- [ ] **Impact:** Shows realistic backtest when loss limits are enforced

---

### FR9: Statistical Validation

**FR9.1** Minimum Sample Size
- [ ] **Requirement:** Only trust results with 100+ trades
- [ ] **Detail:**
  - 10 trades = 99% luck
  - 50 trades = 70% luck
  - 100 trades = 40% luck
  - 300+ trades = actually meaningful
- [ ] **Acceptance:** If <100 trades generated, report is "INSUFFICIENT DATA"
- [ ] **Example:**
  ```
  Total trades: 87
  ⚠️  WARNING: Sample size too small (<100)
  Results may be due to luck, not skill
  ```

**FR9.2** Confidence Intervals**
- [ ] **Requirement:** Show uncertainty ranges, not just point estimates
- [ ] **Detail:**
  - Don't say: "Win rate = 61%"
  - DO say: "Win rate = 61% (95% CI: 55%-67%)"
  - Shows range where true win rate probably is
- [ ] **Calculation:** 95% confidence interval using binomial distribution

**FR9.3** Statistical Significance Testing**
- [ ] **Requirement:** Test: "Is this result real or just luck?"
- [ ] **Detail:**
  - Null hypothesis: System has 50% win rate (coin flip)
  - Alternative: System has >50% win rate (has skill)
  - Run statistical test (binomial test)
  - Report p-value
- [ ] **Acceptance:**
  - p < 0.05: Result is statistically significant ✓
  - p > 0.05: Could just be luck ✗

---

### FR10: Report Transparency

**FR10.1** Full Disclosure in Reports
- [ ] **Requirement:** Show ALL assumptions and limitations
- [ ] **Section 1: Assumptions**
  ```
  - No slippage assumed in entry/exit
  - Trades filled at exact close price
  - No commissions included
  - Liquidity: assumed infinite
  - Data source: Binance API
  - Data period: 2023-2025
  - Timeframe: 4H only
  ```
- [ ] **Section 2: Limitations**
  ```
  - Out-of-sample period: only 3 months
  - Bear market testing: 1 month of data
  - Parameter sensitivity: not tested
  ```

**FR10.2** Worst-Case Scenario Disclosure
- [ ] **Requirement:** Show what COULD go wrong
- [ ] **Detail:**
  ```
  Backtest results: +70% profit
  Realistic expectations:
  - Best case: +35% (half of backtest)
  - Likely case: +15% (quarter of backtest)
  - Worst case: -20% (opposite of backtest)
  ```

**FR10.3** Comparison to Buy-and-Hold**
- [ ] **Requirement:** Show performance vs simple baseline
- [ ] **Detail:**
  ```
  Signal system:      61% win rate, +12% profit, Sharpe 0.57
  Buy-and-hold BTC:   50% win rate, +18% profit, Sharpe 0.61
  
  Conclusion: System underperforms buy-and-hold on risk-adjusted basis
  Consider: Is system worth the complexity?
  ```

---

## PART 3: VALIDATION CHECKPOINTS

### Bias Validation Checklist

**Before You Trust Your Backtest:**

```
LOOK-AHEAD BIAS:
☐ Signal uses only data available at signal time?
☐ No future candle data used?
☐ Timing validated in report?

SURVIVORSHIP BIAS:
☐ Include delisted/crashed assets?
☐ Show impact of dead assets?
☐ Report bias magnitude?

OVERFITTING:
☐ Out-of-sample testing done?
☐ Out-of-sample results within 10% of validation?
☐ Parameter sensitivity tested?

DATA SNOOPING:
☐ Parameters locked before backtest?
☐ Only ONE backtest run reported?
☐ P-value shows significance?

COSTS:
☐ Slippage included (0.05-0.50%)?
☐ Commissions included (0.01-0.10%)?
☐ Spread included (0.02-0.10%)?
☐ Total costs 0.2-0.8% per trade?

REGIME TESTING:
☐ Bull market tested?
☐ Bear market tested?
☐ Sideways market tested?
☐ Crash periods tested?
☐ Results within 10% across regimes?

MARKET GAPS:
☐ Weekend gaps accounted for?
☐ Holiday gaps accounted for?
☐ Data completeness >95%?

POSITION SIZING:
☐ Fixed position size (not optimized)?
☐ Margin limits enforced?
☐ Leverage limits enforced?
☐ Daily/weekly loss limits enforced?

STATISTICS:
☐ 100+ trades minimum?
☐ Confidence intervals shown?
☐ P-value reported?
☐ Statistical significance tested?

REPORTING:
☐ All assumptions listed?
☐ Limitations disclosed?
☐ Worst-case scenario shown?
☐ Comparison to baseline provided?
```

---

## PART 4: DELIVERABLES

### Reports to Generate

1. **`bias_analysis_report.html`**
   - Look-ahead bias check ✓/✗
   - Survivorship bias magnitude
   - Overfitting analysis (train/validation/OOS comparison)
   - Data snooping risk
   - Cost impact analysis
   - Regime breakdown

2. **`robustness_report.csv`**
   - Parameter sensitivity table
   - Results by regime (bull/bear/sideways)
   - Results by time period (year-by-year)
   - Results with/without costs
   - Results with/without delisted assets

3. **`risk_disclosure.txt`**
   - All assumptions listed
   - All limitations listed
   - Worst-case scenarios
   - What to watch for in live trading

4. **`confidence_analysis.csv`**
   - Win rate with 95% confidence interval
   - Sharpe ratio with confidence interval
   - P-value for statistical significance
   - Sample size and adequacy

---

## PART 5: SUCCESS CRITERIA

### System Passes Anti-Bias Validation If:

✅ **Look-Ahead Bias:**
- [ ] All signals use only historical data (before signal time)
- [ ] No forward data in any calculation
- [ ] Timing audit shows 100% compliance

✅ **Survivorship Bias:**
- [ ] Includes all assets (delisted + active)
- [ ] Impact of dead assets quantified
- [ ] Bias magnitude <10% OR explicitly acknowledged

✅ **Overfitting:**
- [ ] Out-of-sample results within 10% of validation
- [ ] Parameter sensitivity shows robustness (results within 10% at ±10% variation)
- [ ] Works across bull, bear, sideways markets

✅ **Data Snooping:**
- [ ] Parameters locked before backtest
- [ ] P-value < 0.05 (statistically significant)
- [ ] Result not due to luck

✅ **Costs:**
- [ ] Realistic slippage included (0.05-0.50%)
- [ ] Commissions included
- [ ] Profit after costs still positive

✅ **Regime Testing:**
- [ ] Results stable across bull/bear/sideways
- [ ] Crashes specifically tested
- [ ] No regime-specific optimization

✅ **Statistics:**
- [ ] 100+ trades minimum
- [ ] Confidence intervals shown
- [ ] Statistical significance p < 0.05

✅ **Reporting:**
- [ ] All assumptions transparent
- [ ] Limitations disclosed
- [ ] Worst-case scenarios realistic

### Red Flags (System FAILS if ANY present):

🚩 Out-of-sample results >20% worse than validation (overfitted)
🚩 Win rate heavily dependent on parameter tweaks (not robust)
🚩 Results driven by 1-2 good trades out of 50 (luck)
🚩 <100 total trades (insufficient sample)
🚩 Only works in bull markets (regime-specific)
🚩 Costs not included (unrealistic)
🚩 Includes delisted assets but shows zero loss (data error)
🚩 P-value > 0.10 (statistically insignificant)
🚩 Parameters adjusted after seeing results (data snooping)
🚩 No out-of-sample testing (overfitting unknown)

---

## PART 6: IMPLEMENTATION NOTES

### Why This Matters

**Real Story:**
- Trader backtests system: 68% win rate, +30% profit
- Goes live with $100k account
- First month: -$18k loss (-18%)
- Why? All the biases above
- System was overfit to 2023 data, doesn't work in 2025

**With These Requirements:**
- Backtest accurately shows: 55% win rate, +8% profit after costs
- Trader adjusts expectations
- Goes live with $100k, sees: +7.8% month 1 (matches backtest!)
- System works because it was tested properly

---

## PART 7: TIMELINE & EFFORT

| Task | Hours | Effort |
|------|-------|--------|
| Add bias detection | 3 | 👤 |
| Out-of-sample testing | 2 | 👤 |
| Parameter sensitivity | 3 | 👤👤 |
| Cost modeling | 2 | 👤 |
| Regime breakdown | 2 | 👤 |
| Statistical testing | 2 | 👤 |
| Comprehensive reporting | 3 | 👤👤 |
| **TOTAL** | **17 hours** | **Part of main effort** |

**Can be integrated into main 4-phase system (doesn't double the work).**

