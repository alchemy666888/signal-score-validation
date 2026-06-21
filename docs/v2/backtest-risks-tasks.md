# BACKTESTING RISK MITIGATION — Tasks

## Overview

**Total Additional Effort:** ~12 hours (integrates with main 17-hour effort)  
**These tasks extend the original Phase 1-4 system, not replace it**

---

## EPIC 1: LOOK-AHEAD BIAS DETECTION (2 hours)

### Task B1.1: Implement Temporal Boundary Checker
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 60 min  
**File:** `src/bias_detection/look_ahead_checker.py`  
**Dependency:** Task 3.1 (calculate_all_indicators)

**Description:**
Create validator that ensures all signal data is from BEFORE signal time.

**Key Functions:**
```python
def validate_candle_closure_time(timestamp):
    """Check signal only at 4H boundaries (00:00, 04:00, 08:00, etc)."""
    pass

def validate_data_timestamp(signal_time, data_timestamps):
    """Verify all indicator data is from signal_time or earlier."""
    pass

def audit_trail_log(signal_id, signal_time, data_used):
    """Log exact timestamps of all data used in signal calculation."""
    pass

def generate_look_ahead_report(audit_logs):
    """
    Return:
    - Signals analyzed: 1,200
    - Violations found: 0
    - % clean: 100%
    """
    pass
```

**Acceptance Criteria:**
- [ ] All signals validated for temporal correctness
- [ ] Violations detected and reported
- [ ] 100% of signals use only historical data
- [ ] Audit trail logged for spot-checking

**Testing:**
```python
# Test: Signal at 16:00 using data from 20:00 → FAIL
signal_time = datetime(2025, 6, 20, 16, 0)
data_time = datetime(2025, 6, 20, 20, 0)  # 4 hours in future
is_valid = validate_data_timestamp(signal_time, {'ema20': data_time})
assert not is_valid, "Should reject future data"
```

---

### Task B1.2: Integrate Look-Ahead Check into Main Backtest
**Status:** 🟦 TODO  
**Story Points:** 1  
**Time Estimate:** 30 min  
**File:** `src/backtest.py`  
**Dependency:** Task B1.1

**Description:**
Run look-ahead validation alongside main backtest, add to reports.

**Integration Point:**
```python
# In backtest() function, after signal_score calculation:
for signal in signals:
    is_valid = look_ahead_checker.validate_signal(signal)
    if not is_valid:
        log_violation(signal)

# In report generation:
look_ahead_report = look_ahead_checker.generate_look_ahead_report()
export_to_report(look_ahead_report)
```

**Acceptance Criteria:**
- [ ] Look-ahead check runs without errors
- [ ] Report included in backtest output
- [ ] Violations flagged (if any found)

---

## EPIC 2: SURVIVORSHIP BIAS DETECTION (2 hours)

### Task B2.1: Create Delisted Assets Tracker
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 60 min  
**File:** `src/bias_detection/survivorship_checker.py`  
**Config:** `config/delisted_assets.json`  
**Dependency:** Task 2.1 (data fetching)

**Description:**
Track all assets including delisted/crashed ones during backtest period.

**Key Functions:**
```python
def load_delisted_assets(config_file):
    """Load list of delisted assets and dates from config."""
    pass

def mark_delisting_impact(asset, delisting_date, delisting_price, entry_price):
    """
    Calculate impact of asset delisting.
    
    Example:
    - Entered at $100
    - Asset delisted at $1
    - Loss: -99%
    """
    pass

def calculate_survivorship_bias_magnitude():
    """
    Compare:
    - Win rate if only survivors: 67%
    - Win rate with all assets: 52%
    - Bias: +15 percentage points
    """
    pass

def generate_survivorship_report():
    """
    Output:
    Assets tested: 50
    Still trading: 35 (70%)
    Delisted: 15 (30%)
    
    Bias magnitude: +15% (SIGNIFICANT)
    
    Recommendation: Results inflated, use lower targets
    """
    pass
```

**Configuration File:** `config/delisted_assets.json`
```json
{
  "delisted_history": [
    {
      "symbol": "LUNA",
      "delisting_date": "2022-06-15",
      "delisting_price": 1.50,
      "reason": "collapse",
      "included_in_backtest": true
    },
    {
      "symbol": "FTX",
      "delisting_date": "2022-11-10",
      "delisting_price": 0.00,
      "reason": "fraud",
      "included_in_backtest": true
    }
  ]
}
```

**Acceptance Criteria:**
- [ ] All delisted assets loaded from config
- [ ] Positions in delisted assets closed at delisting price
- [ ] Loss recorded as -100% or actual delisting price
- [ ] Bias magnitude calculated
- [ ] Report shows impact clearly

**Testing:**
```python
# Test: Asset delists mid-backtest
trades_df = run_backtest(...)
assert 'LUNA' in trades_df['asset'].values
luna_trade = trades_df[trades_df['asset'] == 'LUNA'].iloc[0]
assert luna_trade['exit_price'] == 1.50  # Delisting price
assert luna_trade['pnl_pct'] < -0.95  # Nearly -100%
```

---

### Task B2.2: Compare Survivor vs Total Win Rates
**Status:** 🟦 TODO  
**Story Points:** 1  
**Time Estimate:** 30 min  
**File:** `src/bias_detection/survivorship_checker.py`  
**Dependency:** Task B2.1

**Description:**
Calculate win rate twice: once with survivors only, once with all.

**Acceptance Criteria:**
- [ ] Both win rates calculated
- [ ] Bias magnitude computed
- [ ] Report clearly shows difference
- [ ] Recommendation provided (if bias is large)

---

## EPIC 3: OVERFITTING DETECTION (3 hours)

### Task B3.1: Implement Data Splitting (Train/Val/OOS)
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 60 min  
**File:** `src/bias_detection/overfit_detector.py`  
**Dependency:** Task 2.2 (data loading)

**Description:**
Split historical data into 3 periods for proper validation.

**Key Functions:**
```python
def split_data(df, splits={'train': 0.50, 'val': 0.25, 'oos': 0.25}):
    """
    Split data chronologically:
    - Train (50%): Use to design signal
    - Validation (25%): Test on new data
    - OOS (25%): Final proof (never seen before)
    
    IMPORTANT: Chronological split (not random!)
    """
    total = len(df)
    train_end = int(total * splits['train'])
    val_end = train_end + int(total * splits['val'])
    
    return {
        'train': df[:train_end],
        'val': df[train_end:val_end],
        'oos': df[val_end:]
    }

def backtest_on_all_splits(signal_scorer, splits):
    """Run backtest on each split separately."""
    results = {}
    for split_name, split_df in splits.items():
        results[split_name] = run_backtest(split_df, signal_scorer)
    return results

def detect_overfitting(results, tolerance=0.10):
    """
    Check if results degrade too much from train→val→OOS
    
    Good: Train 65%, Val 62%, OOS 60% (degradation <5%)
    Bad: Train 70%, Val 55%, OOS 40% (degradation >25%, overfit!)
    """
    train_wr = results['train']['win_rate']
    val_wr = results['val']['win_rate']
    oos_wr = results['oos']['win_rate']
    
    val_degradation = (train_wr - val_wr) / train_wr
    oos_degradation = (train_wr - oos_wr) / train_wr
    
    is_overfit = max(val_degradation, oos_degradation) > tolerance
    
    return {
        'is_overfit': is_overfit,
        'val_degradation': val_degradation,
        'oos_degradation': oos_degradation,
        'recommendation': 'ACCEPT' if not is_overfit else 'REJECT'
    }
```

**Acceptance Criteria:**
- [ ] Data split chronologically (not randomly)
- [ ] All 3 splits have sufficient data (>500 candles each)
- [ ] Split dates logged in report
- [ ] Results shown for all 3 periods

**Testing:**
```python
splits = split_data(df)
assert len(splits['train']) == len(df) * 0.5
assert len(splits['val']) == len(df) * 0.25
assert len(splits['oos']) == len(df) * 0.25
assert splits['train'].index[-1] < splits['val'].index[0]  # Chronological
```

---

### Task B3.2: Compare Train/Validation/OOS Results
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 60 min  
**File:** `src/bias_detection/overfit_detector.py`  
**Dependency:** Task B3.1

**Description:**
Run backtest on all 3 splits and compare results.

**Output Format:**
```
Overfitting Analysis
════════════════════

Period         | Win Rate | Sharpe | Max DD
───────────────┼──────────┼────────┼───────
Training (50%) | 65%      | 0.82   | -12%
Validation(25%)| 62%      | 0.75   | -14%
OOS (25%)      | 60%      | 0.68   | -16%

Degradation train→val:  -3% (acceptable)
Degradation train→OOS:  -5% (acceptable)

Status: ✓ NOT OVERFIT (degradation <10%)
```

**Acceptance Criteria:**
- [ ] All 3 periods backtested
- [ ] Results compared clearly
- [ ] Degradation calculated
- [ ] Pass/fail verdict issued
- [ ] Report shows which period to trust most (OOS)

---

### Task B3.3: Parameter Sensitivity Testing
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 60 min  
**File:** `src/bias_detection/overfit_detector.py`  
**Dependency:** Task B3.2

**Description:**
Test if small parameter changes break the system.

**Key Functions:**
```python
def test_parameter_sensitivity(base_param_value, variations=[-0.20, -0.10, -0.05, 0, 0.05, 0.10, 0.20]):
    """
    Test parameter at different values.
    
    Base: RSI threshold 40-70
    Test at:
      - 32-80 (-20%): Results break? 
      - 36-75 (-10%): Results degrade?
      - 40-70 (0%): Baseline
      - 44-65 (+10%): Still work?
      - 48-60 (+20%): Break again?
    """
    results = {}
    for var_pct in variations:
        adjusted_value = base_param_value * (1 + var_pct)
        wr = backtest_with_param(adjusted_value)
        results[var_pct] = wr
    return results

def sensitivity_score(results, tolerance=0.10):
    """
    Rate robustness (0-1):
    - 1.0 = completely insensitive (good!)
    - 0.0 = very sensitive (bad!)
    
    Robustness = % of variations that stay within ±10%
    """
    base_wr = results[0]
    robust = sum(1 for wr in results.values() 
                if abs((wr - base_wr) / base_wr) <= tolerance)
    return robust / len(results)
```

**Output Format:**
```
Parameter Sensitivity Report
════════════════════════════

RSI Threshold (base: 40-70):
  -20% (32-80):  42% win rate  ✗ TOO SENSITIVE
  -10% (36-75):  48% win rate  ✗
   -5% (38-72):  56% win rate  ✓
    0% (40-70):  61% win rate  ✓ (baseline)
   +5% (42-68):  59% win rate  ✓
  +10% (44-65):  55% win rate  ✓
  +20% (48-60):  41% win rate  ✗ TOO SENSITIVE

Robust range: ±10% ✓ (Good, system is robust)
Sensitivity score: 0.71/1.0 (OK)

Recommendation: System is reasonably robust
```

**Acceptance Criteria:**
- [ ] Test all adjustable parameters
- [ ] Results shown across ±20% range
- [ ] Sensitivity score calculated
- [ ] Fragile parameters identified
- [ ] Robustness rating provided

---

## EPIC 4: DATA SNOOPING PREVENTION (2 hours)

### Task B4.1: Parameter Lock & Audit Trail
**Status:** 🟦 TODO  
**Story Points:** 1  
**Time Estimate:** 30 min  
**File:** `src/bias_detection/snooping_detector.py`  
**Dependency:** Task 1.2 (config loading)

**Description:**
Lock parameters before backtest, prevent changes afterward.

**Key Functions:**
```python
def register_parameters(weights_config):
    """
    Lock parameters at specific timestamp.
    Cannot change after this.
    
    Returns: Registration certificate with timestamp
    """
    locked_config = weights_config.copy()
    locked_time = datetime.now()
    
    return {
        'locked_config': locked_config,
        'locked_timestamp': locked_time,
        'locked_hash': hashlib.sha256(str(locked_config).encode()).hexdigest()
    }

def verify_parameter_lock(current_config, locked_config):
    """Check: Have parameters been changed since lock?"""
    if current_config != locked_config:
        raise ValueError("PARAMETER LOCK VIOLATED! Parameters changed after locking.")
    return True

def audit_trail():
    """Log:
    - Parameters locked at: 2025-01-15 14:23:00
    - Backtest run at: 2025-01-15 14:25:00 (2 min later)
    - Parameters changed? NO ✓
    """
    pass
```

**Acceptance Criteria:**
- [ ] Parameters locked before backtest
- [ ] Lock timestamp recorded
- [ ] Verification check before backtest runs
- [ ] Audit trail in final report

---

### Task B4.2: Bonferroni Multiple-Testing Correction
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 60 min  
**File:** `src/bias_detection/stat_validator.py`  
**Dependency:** Task 4.1 (statistics)

**Description:**
Adjust p-values for multiple testing across 12+ assets.

**Key Functions:**
```python
def bonferroni_correction(p_value, num_tests):
    """
    Adjust significance threshold for multiple tests.
    
    Normal: p < 0.05 (5% chance of false positive)
    With 12 tests: p < 0.05/12 = 0.0042 (corrected)
    
    Prevents finding lucky results by testing 1,000 times
    """
    adjusted_threshold = 0.05 / num_tests
    is_significant = p_value < adjusted_threshold
    return adjusted_threshold, is_significant

def snooping_risk_assessment():
    """
    Report:
    - Single backtest run: ✓ (good)
    - Parameters locked: ✓ (good)
    - Bonferroni corrected: ✓ (good)
    - Overall snooping risk: LOW ✓
    """
    pass
```

**Acceptance Criteria:**
- [ ] P-value calculated before Bonferroni
- [ ] P-value corrected after Bonferroni
- [ ] Both values shown in report
- [ ] Interpretation provided

---

## EPIC 5: COST MODELING (2 hours)

### Task B5.1: Implement Realistic Cost Model
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 60 min  
**File:** `src/bias_detection/cost_model.py`  
**Config:** `config/costs.json`  
**Dependency:** Task 3.5 (enriched data)

**Description:**
Apply realistic slippage, commissions, spreads to all trades.

**Key Functions:**
```python
def calculate_round_trip_cost(asset, liquidity_level='medium'):
    """
    Calculate total cost for entry + exit.
    
    Entry:
      Slippage:   0.10%
      Commission: 0.10%
      Spread:     0.05%
      Subtotal:   0.25%
    
    Exit:
      Same:       0.25%
    
    Round-trip:   0.50%
    """
    costs = {
        'high': 0.004,     # BTC: 0.4% round-trip
        'medium': 0.010,   # Alts: 1.0%
        'low': 0.050,      # Illiquid: 5.0%
    }
    return costs.get(liquidity_level, 0.010)

def apply_costs_to_trades(trades_df):
    """
    Reduce P&L by costs.
    
    Before costs: +1.5% return
    Cost: -0.50% (round-trip)
    After costs: +1.0% return
    """
    trades_df['round_trip_cost'] = trades_df['asset'].apply(
        lambda x: calculate_round_trip_cost(x)
    )
    trades_df['pnl_before_costs'] = trades_df['return_pct']
    trades_df['pnl_after_costs'] = (
        trades_df['return_pct'] - trades_df['round_trip_cost']
    )
    return trades_df

def cost_impact_analysis(backtest_results):
    """
    Compare backtest with/without costs.
    
    Output:
    Profit before costs: +12%
    Profit after costs:  +8%
    Impact:              -33% (1/3 of profits lost to costs)
    """
    pass
```

**Acceptance Criteria:**
- [ ] Cost model configured per asset
- [ ] Costs applied to all trades
- [ ] P&L recalculated with costs
- [ ] Report shows profit reduction
- [ ] Impact magnitude clear

---

### Task B5.2: Integrate Costs into Reports
**Status:** 🟦 TODO  
**Story Points:** 1  
**Time Estimate:** 30 min  
**File:** `src/reporter.py`  
**Dependency:** Task B5.1

**Description:**
Show profit both with and without costs in all reports.

**Output Format:**
```
Cost Impact Summary
═══════════════════

Performance WITHOUT costs:  +12% profit, 61% win rate
Performance WITH costs:     +8% profit, 58% win rate

Cost reduction: -4% profit (-33% reduction)
Affected by: Slippage, commissions, spreads

Interpretation: This is normal and expected
Adjust expectations: Plan for 8% not 12%
```

**Acceptance Criteria:**
- [ ] Both metrics shown in all reports
- [ ] Cost breakdown detailed
- [ ] Impact interpreted for user

---

## EPIC 6: REGIME ANALYSIS (2 hours)

### Task B6.1: Regime Detection & Classification
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 60 min  
**File:** `src/bias_detection/regime_analyzer.py`  
**Config:** `config/regime_periods.json`  
**Dependency:** Task 3.1 (indicators)

**Description:**
Classify each period as BULL, BEAR, SIDEWAYS, CRASH.

**Key Functions:**
```python
def detect_regime(price_series, sma200, volatility):
    """
    Classify market regime:
    
    BULL:     price > SMA200 + positive trend
    BEAR:     price < SMA200 + negative trend
    SIDEWAYS: price ≈ SMA200 + low volatility
    CRASH:    big drops + high volatility spike
    """
    if price > sma200 and trend_positive:
        return 'BULL'
    elif price < sma200 and trend_negative:
        return 'BEAR'
    elif abs(price - sma200) < sma200 * 0.05 and vol_low:
        return 'SIDEWAYS'
    elif volatility_high and price_drop:
        return 'CRASH'
    else:
        return 'MIXED'

def backtest_by_regime(backtest_results, regimes):
    """Run backtest separately for each regime."""
    results_by_regime = {}
    for regime in ['BULL', 'BEAR', 'SIDEWAYS', 'CRASH']:
        regime_data = filter_by_regime(backtest_results, regime)
        results_by_regime[regime] = analyze(regime_data)
    return results_by_regime

def regime_robustness_check(results_by_regime):
    """
    Check: System works across ALL regimes?
    
    GOOD: Bull 65%, Bear 60%, Sideways 58% (all >55%, spread <10%)
    BAD:  Bull 70%, Bear 35%, Sideways 40% (only works in bull!)
    """
    win_rates = {r: res['wr'] for r, res in results_by_regime.items()}
    spread = max(win_rates.values()) - min(win_rates.values())
    is_robust = spread < 0.10
    return is_robust, spread
```

**Acceptance Criteria:**
- [ ] All candles classified into regime
- [ ] Each regime has >100 candles
- [ ] Backtest results shown per regime
- [ ] Robustness verdict issued

---

### Task B6.2: Integrate Regime Reporting
**Status:** 🟦 TODO  
**Story Points:** 1  
**Time Estimate:** 30 min  
**File:** `src/reporter.py`  
**Dependency:** Task B6.1

**Description:**
Add regime breakdown to final reports.

**Output Format:**
```
Regime Performance Breakdown
════════════════════════════

Bull Market (2020-2021):
  Win Rate:    67%
  Profit:      +15%
  Trades:      142
  Max DD:      -8%

Bear Market (2022):
  Win Rate:    55%
  Profit:      +2%
  Trades:      89
  Max DD:      -18%

Sideways (2023-2024):
  Win Rate:    58%
  Profit:      +6%
  Trades:      115
  Max DD:      -12%

Overall:       59% win rate (robust across regimes ✓)
```

**Acceptance Criteria:**
- [ ] Regime breakdown included in report
- [ ] Robustness assessment provided
- [ ] Red flags if system only works in one regime

---

## EPIC 7: MARKET GAP HANDLING (1 hour)

### Task B7.1: Detect & Account for Gaps
**Status:** 🟦 TODO  
**Story Points:** 1  
**Time Estimate:** 60 min  
**File:** `src/bias_detection/gap_handler.py`  
**Dependency:** Task 2.2 (data loading)

**Description:**
Detect weekend/holiday gaps and adjust for realistic exits.

**Key Functions:**
```python
def detect_gaps(price_series, threshold=0.02):
    """Find price jumps > 2% between candles."""
    gaps = price_series.pct_change().abs() > threshold
    return gaps

def adjust_exits_for_gaps(trades_df, price_data):
    """
    If exit on Friday, entry on Monday:
    Adjust for actual Monday gap.
    
    Example:
    Exit Friday close: 63,000
    Monday open: 61,000 (gap!)
    Adjusted exit: 61,000
    """
    for idx, trade in trades_df.iterrows():
        if trade['exit_day'] == 'Friday':
            monday_price = get_monday_open(trade['exit_date'])
            trades_df.loc[idx, 'exit_price'] = monday_price
            trades_df.loc[idx, 'gap_adjusted'] = True
    return trades_df

def gap_impact_report():
    """
    Report gaps detected and impact.
    
    Gaps detected: 45 / 2190 (2.1%)
    Average gap: 0.8%
    Max gap: 5.2% (weekend gap)
    
    Impact on backtest: -0.5% profit (acceptable)
    """
    pass
```

**Acceptance Criteria:**
- [ ] Gaps detected automatically
- [ ] Exits adjusted for gaps
- [ ] Impact reported
- [ ] Separate report on gap handling

---

## EPIC 8: STATISTICAL VALIDATION (1 hour)

### Task B8.1: Sample Size & Confidence Intervals
**Status:** 🟦 TODO  
**Story Points:** 1  
**Time Estimate:** 60 min  
**File:** `src/bias_detection/stat_validator.py`  
**Dependency:** Task 4.1 (statistics)

**Description:**
Calculate confidence intervals and check sample size adequacy.

**Key Functions:**
```python
def minimum_sample_size(confidence=0.95, margin=0.05):
    """How many trades do we need?"""
    # Formula: n = (z^2 * p * (1-p)) / margin^2
    # At p=0.5 (worst case), z=1.96 (95% confidence)
    n = (1.96 ** 2 * 0.25) / (0.05 ** 2)
    return int(n)  # Returns ~385

def confidence_interval_binomial(wins, total, confidence=0.95):
    """
    Calculate win rate uncertainty range.
    
    61 wins out of 100 trades:
    95% CI: 51% to 71%
    
    Interpretation: True win rate is 61%, could be 51-71%
    """
    from scipy.stats import binom
    p = wins / total
    z = 1.96 if confidence == 0.95 else 2.576
    margin = z * (p * (1-p) / total) ** 0.5
    return (p - margin, p + margin)

def p_value_test(wins, total, null=0.50):
    """
    Is this win rate real or luck?
    
    H0: 50% (coin flip, no skill)
    H1: >50% (has skill)
    
    p-value < 0.05 → Significant (real!)
    p-value > 0.05 → Not significant (luck)
    """
    from scipy.stats import binom_test
    return binom_test(wins, total, null, alternative='greater')
```

**Acceptance Criteria:**
- [ ] Sample size checked (minimum 100 trades)
- [ ] Confidence intervals calculated
- [ ] P-value reported
- [ ] Statistical significance assessment provided
- [ ] Clear interpretation for non-statisticians

---

## EPIC 9: COMPREHENSIVE BIAS REPORTING (2 hours)

### Task B9.1: Generate Bias Analysis Report (HTML)
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 90 min  
**File:** `src/reporter.py`  
**Dependency:** All bias detection tasks (B1-B8)

**Description:**
Create single HTML report showing all bias checks.

**Sections:**
1. **Executive Summary**
   - Pass/fail on all 8 bias types
   - Overall verdict

2. **Look-Ahead Bias Check**
   - Signals analyzed: 1,200
   - Violations: 0
   - Status: ✓ PASS

3. **Survivorship Bias Analysis**
   - Assets tested: 50
   - Delisted: 15
   - Bias magnitude: +8%
   - Impact: Acknowledged

4. **Overfitting Analysis**
   - Train win rate: 65%
   - Validation win rate: 62%
   - OOS win rate: 60%
   - Degradation: -5% (acceptable)
   - Status: ✓ PASS

5. **Data Snooping Risk**
   - Parameters locked: Yes ✓
   - Single backtest: Yes ✓
   - P-value: 0.0032
   - Bonferroni corrected: 0.0011
   - Significant: Yes ✓

6. **Cost Impact**
   - Profit before costs: +12%
   - Profit after costs: +8%
   - Cost impact: -33%

7. **Regime Robustness**
   - Bull: 65% win rate
   - Bear: 60% win rate
   - Sideways: 58% win rate
   - Robust: Yes ✓ (all >55%)

8. **Market Gaps**
   - Gaps detected: 45
   - Impact: -0.5%

9. **Statistical Validation**
   - Sample size: 342 trades (adequate, >100)
   - Confidence interval: 61% ± 5.2%
   - P-value: 0.003 (significant)

10. **Risk Disclosure**
    - Assumptions listed
    - Limitations disclosed
    - Worst-case scenarios

**Acceptance Criteria:**
- [ ] All 8 bias types checked
- [ ] HTML renders correctly
- [ ] All metrics visible
- [ ] Clear pass/fail verdicts
- [ ] Professional appearance

---

### Task B9.2: Generate Risk Disclosure Document
**Status:** 🟦 TODO  
**Story Points:** 1  
**Time Estimate:** 30 min  
**File:** `reports/risk_disclosure.txt`  
**Dependency:** All bias tasks

**Description:**
Text file listing all assumptions and limitations.

**Contents:**
```
RISK DISCLOSURE & IMPORTANT ASSUMPTIONS
════════════════════════════════════════

ASSUMPTIONS (what we assumed, may not be true):
- Trades filled at exact close price (reality: slippage)
- No commission or spread (reality: ~0.5% costs)
- Infinite liquidity (reality: limited buying/selling)
- No market gaps (reality: weekends, holidays gap)
- Parameters never change (reality: may need adjustment)
- Historical patterns repeat (reality: markets evolve)

LIMITATIONS (what we didn't test):
- Out-of-sample period: only 3 months (short)
- Bear market testing: 1 month only (insufficient)
- Parameter sensitivity: tested ±10%, not ±50%
- Regime stability: only 2 years of data
- Tail risk events: not specifically tested

WORST-CASE SCENARIOS (realistic expectations):
- Backtest: +70% annual profit
- Best case (50% of backtest): +35% annual
- Likely case (25% of backtest): +17.5% annual
- Realistic case: +8-12% annual
- Worst case: -20% annual (if market regime shifts)

WHAT TO WATCH FOR IN LIVE TRADING:
- If win rate drops below 50%: STOP, re-evaluate
- If max drawdown exceeds -20%: STOP, protect capital
- If market regime changes: Revisit strategy
- If new delisting occurs: Update assumptions

NEXT STEPS:
1. Do 2-4 weeks of PAPER TRADING (simulated, no real money)
2. Compare paper trading results to backtest
3. If within 20% of backtest: proceed to small live trading
4. Start with 10% of intended allocation
5. Scale up gradually as system proves itself
```

**Acceptance Criteria:**
- [ ] All assumptions listed
- [ ] All limitations disclosed
- [ ] Worst-case scenarios realistic
- [ ] Clear action items provided
- [ ] Warning flags identified

---

## Integration Summary

These 9 epics integrate into main backtest like this:

```
ORIGINAL SYSTEM (Phase 1-4)         NEW BIAS DETECTION
───────────────────────────          ──────────────────
1. Data Collection          →        B1. Look-Ahead Check
                            →        B2. Survivorship Check
                            
2. Signal Calculation       →        B4. Snooping Lock
                            
3. Statistical Analysis     →        B8. Statistical Validation
                            
4. Drawdown Analysis        →        B3. Overfitting Check
                            →        B5. Cost Modeling
                            →        B6. Regime Analysis
                            →        B7. Gap Handling
                            
REPORTS                             B9. Comprehensive Bias Report
───────────────────────────         + Risk Disclosure
```

---

## Timeline & Dependencies

| Epic | Tasks | Hours | Depends On |
|------|-------|-------|-----------|
| B1 | B1.1, B1.2 | 2 | Main Phase 3 |
| B2 | B2.1, B2.2 | 2 | Main Phase 1 |
| B3 | B3.1, B3.2, B3.3 | 3 | Main Phase 2 |
| B4 | B4.1, B4.2 | 2 | Main Phase 1 |
| B5 | B5.1, B5.2 | 2 | Main Phase 3 |
| B6 | B6.1, B6.2 | 2 | Main Phase 1 |
| B7 | B7.1 | 1 | Main Phase 1 |
| B8 | B8.1 | 1 | Main Phase 4 |
| B9 | B9.1, B9.2 | 2 | All B tasks |
| **TOTAL** | **19 tasks** | **~12 hours** | **Parallel to main** |

---

## Success Criteria for Bias Detection

### All 8 Bias Types Addressed

✅ **Look-Ahead Bias:** No future data in signals (B1)
✅ **Survivorship Bias:** Delisted assets included (B2)  
✅ **Overfitting:** Train/Val/OOS shows <10% degradation (B3)
✅ **Data Snooping:** Parameters locked, p < 0.05 (B4)
✅ **Costs:** Realistic slippage applied, profit reduced (B5)
✅ **Regime Bias:** System works in bull, bear, sideways (B6)
✅ **Gap Handling:** Weekends accounted for (B7)
✅ **Statistical:** 100+ trades, confidence intervals shown (B8)

### Final Output: TRUSTED BACKTEST

If all pass:
- ✅ Backtest results are **reliable**
- ✅ Can trust for live trading decision
- ✅ Expectations realistic (not inflated)
- ✅ Ready for paper trading validation

---

## Red Flags (System FAILS if any present)

🚩 OOS results >20% worse than validation (overfit)
🚩 Win rate only works in 1 regime (fragile)
🚩 Delisted assets hidden or excluded (survivorship bias)
🚩 Parameters adjusted after seeing results (snooping)
🚩 Profit drops >50% after costs (unrealistic assumptions)
🚩 <100 total trades (insufficient sample)
🚩 P-value > 0.10 (not statistically significant)

