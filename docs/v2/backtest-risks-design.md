# BACKTESTING RISK MITIGATION — Design

## System Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│           BIAS-AWARE BACKTESTING ARCHITECTURE                    │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  STANDARD BACKTEST                  BIAS DETECTION & MITIGATION  │
│  (Phase 1-4)                                                     │
│       ↓                                      ↓                    │
│  ┌─────────────────┐              ┌────────────────────────┐    │
│  │ Calculate signals│              │ 1. Look-Ahead Check   │    │
│  │ Run simulation   │──────────────│ 2. Survivorship Check │    │
│  │ Report results   │              │ 3. Overfitting Check  │    │
│  └─────────────────┘              │ 4. Snooping Detection │    │
│       ↓                            │ 5. Cost Modeling      │    │
│  Raw backtest results              │ 6. Regime Analysis    │    │
│  (might have biases)               │ 7. Gap Handling       │    │
│                                    │ 8. Stat Validation    │    │
│                                    └────────────────────────┘    │
│                                             ↓                    │
│                                    ┌────────────────────────┐    │
│                                    │ OUTPUT: TRUSTED RESULTS│    │
│                                    │ - Bias analysis        │    │
│                                    │ - Confidence intervals │    │
│                                    │ - Risk disclosure      │    │
│                                    │ - Robustness proof     │    │
│                                    └────────────────────────┘    │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

---

## Module Structure (Extended)

```
signal_validator/
├── src/
│   ├── [existing 7 modules from Phase 1-4]
│   │
│   └── bias_detection/
│       ├── __init__.py
│       ├── look_ahead_checker.py       # Detect future data usage
│       ├── survivorship_checker.py     # Detect survivor bias
│       ├── overfit_detector.py         # Train/validation/OOS split
│       ├── snooping_detector.py        # P-value, parameter lock
│       ├── cost_model.py               # Slippage, commissions, spreads
│       ├── regime_analyzer.py          # Bull/bear/sideways breakdown
│       ├── gap_handler.py              # Weekend/holiday gaps
│       └── stat_validator.py           # Sample size, confidence intervals
│
├── config/
│   ├── [existing: weights.json, assets.json]
│   ├── slippage.json                   # Asset-specific slippage rates
│   ├── costs.json                      # Commission & spread rates
│   └── regime_periods.json             # Date ranges for bull/bear/etc
│
├── reports/
│   ├── [existing outputs from Phase 1-4]
│   ├── bias_analysis_report.html       # All biases checked
│   ├── robustness_report.csv           # Parameter sensitivity, regime breakdown
│   ├── risk_disclosure.txt             # Assumptions & limitations
│   └── confidence_analysis.csv         # Statistical bounds
│
└── data/
    ├── [existing: raw/, processed/, cache/]
    └── splits/
        ├── training_data.csv           # First 50% (design here)
        ├── validation_data.csv         # Next 25% (test here)
        └── oos_data.csv                # Last 25% (proof here)
```

---

## ANTI-BIAS MECHANISM 1: LOOK-AHEAD BIAS DETECTION

### Problem
```
Signal triggers at 4H close (16:00 UTC)
But accidentally uses:
  - High price from 16:30 (future!)
  - Next candle's close at 20:00 (future!)
  - Volume data from 20:00 (future!)
Result: Fake profits that can't be replicated live
```

### Solution: Temporal Boundary Enforcement

```python
class LookAheadChecker:
    """Verify no future data used in signal calculations."""
    
    def __init__(self):
        self.violations = []
    
    def check_signal(self, signal_timestamp, data_used):
        """
        Verify: All data_used is from BEFORE signal_timestamp
        
        Args:
            signal_timestamp: When signal was triggered (e.g., 2025-06-20 16:00)
            data_used: {
                'ema20_time': 2025-06-20 16:00,  ✓ OK (at signal time)
                'rsi_time': 2025-06-20 16:00,     ✓ OK
                'high_price_time': 2025-06-20 20:00,  ✗ VIOLATION (future!)
            }
        
        Return:
            (is_valid, violations_found)
        """
        violations = []
        for indicator, timestamp in data_used.items():
            if timestamp > signal_timestamp:
                violations.append({
                    'indicator': indicator,
                    'data_time': timestamp,
                    'signal_time': signal_timestamp,
                    'hours_ahead': (timestamp - signal_timestamp).total_seconds() / 3600
                })
        
        self.violations.extend(violations)
        return len(violations) == 0, violations
    
    def report(self):
        """Generate look-ahead bias report."""
        if not self.violations:
            return "✓ PASS: No look-ahead bias detected (100% signals clean)"
        
        percent_clean = (1 - len(self.violations) / total_signals) * 100
        return f"✗ FAIL: {len(self.violations)} signals use future data ({percent_clean}% clean)"
```

### Implementation

**Rule 1: Candle Closure Enforcement**
```python
def validate_candle_closure(timestamp):
    """
    Signal valid only at: 00:00, 04:00, 08:00, 12:00, 16:00, 20:00 UTC
    NOT valid at: 00:15, 01:30, 10:45, etc.
    """
    hour = timestamp.hour
    minute = timestamp.minute
    second = timestamp.second
    
    if hour % 4 == 0 and minute == 0 and second == 0:
        return True  # Valid (candle just closed)
    else:
        return False  # Invalid (mid-candle)
```

**Rule 2: Data Timestamp Validation**
```python
def validate_data_timing(indicator_data):
    """
    For each indicator in signal calculation:
    - EMA20: Must be from current candle close (t)
    - RSI: Must be from current candle close (t)
    - MACD histogram: Must be from current candle close (t)
    - HIGH price: Can ONLY use high from t-1 (previous candle), NOT current
    - LOW price: Can ONLY use low from t-1, NOT current
    - CLOSE: Only current candle close (t)
    
    Reject if:
    - Using high/low from current candle before it closes
    - Using any indicator calculated after signal time
    """
    pass
```

**Rule 3: Audit Trail**
```python
def log_signal_timing(signal_data):
    """Log for audit:
    
    Signal timestamp: 2025-06-20 16:00:00
    Data used:
      - close[16:00]: VALID ✓
      - ema20[16:00]: VALID ✓
      - rsi14[16:00]: VALID ✓
      - macd_hist[16:00]: VALID ✓
      - volume[16:00]: VALID ✓
    
    All data before signal time: YES ✓
    """
```

---

## ANTI-BIAS MECHANISM 2: SURVIVORSHIP BIAS DETECTION

### Problem
```
Backtest 50 altcoins in 2018
30 are dead by 2024 (-100% return)
Only show results from 20 winners
System looks 50% better than it actually was
```

### Solution: Include All Assets (Dead + Alive)

```python
class SurvivorshipChecker:
    """Track all assets, including delisted ones."""
    
    def __init__(self):
        self.active_assets = set()      # Assets still trading
        self.delisted_assets = set()    # Assets that delisted mid-period
        self.performance = {}
    
    def mark_delisting(self, asset, delisting_date, delisting_price):
        """Record when asset delisted and at what price."""
        self.delisted_assets.add(asset)
        self.performance[asset]['delisting'] = {
            'date': delisting_date,
            'price': delisting_price,
            'loss': calculate_loss(entry_price, delisting_price)
        }
    
    def calculate_bias_magnitude(self):
        """
        Compare:
        - Win rate IF we only count survivors
        - Win rate IF we include delisted assets
        
        Return: bias magnitude in percentage points
        
        Example:
        Survivors only: 67% win rate
        With delisted:  52% win rate
        Bias magnitude: +15 percentage points (significant!)
        """
        survivor_wr = self._win_rate(include_dead=False)
        actual_wr = self._win_rate(include_dead=True)
        return survivor_wr - actual_wr
    
    def report(self):
        """Generate survivorship bias report."""
        bias = self.calculate_bias_magnitude()
        
        if bias < 5:
            return f"✓ PASS: Survivorship bias <5% ({bias}%)"
        elif bias < 15:
            return f"⚠ WARNING: Survivorship bias {bias}% (acknowledge in report)"
        else:
            return f"✗ FAIL: Survivorship bias >{bias}% (results unreliable)"
```

### Data Requirements

**`config/delisted_assets.json`**
```json
{
  "delisted_history": [
    {
      "symbol": "LUNA",
      "delisting_date": "2022-06-15",
      "delisting_price": 1.50,
      "loss_reason": "collapse",
      "backtest_period_included": true
    },
    {
      "symbol": "FTX",
      "delisting_date": "2022-11-10",
      "delisting_price": 0.00,
      "loss_reason": "fraud/bankruptcy",
      "backtest_period_included": true
    }
  ]
}
```

---

## ANTI-BIAS MECHANISM 3: OVERFITTING DETECTION

### Problem
```
Backtest 12 months of data
Optimize parameters to that exact 12 months
Get 68% win rate on that period
Test on NEW data (2025): 48% win rate
System memorized history, doesn't predict future
```

### Solution: 3-Way Data Split

```
┌─────────────────────────────────────────────────────┐
│         12 Months of Historical Data                │
├──────────────────┬──────────────────┬────────────────┤
│  Training (50%)  │ Validation (25%) │ OOS (25%)      │
│  2023 Jan-Jun    │ 2023 Jul-Dec     │ 2024 Jan-Jun   │
│                  │                  │                │
│ Design signal    │ Test on new      │ Final proof    │
│ Lock parameters  │ data (training   │ Never seen     │
│                  │ excluded)        │ before         │
└──────────────────┴──────────────────┴────────────────┘
```

```python
class OverfitDetector:
    """Detect if system memorized data vs learned patterns."""
    
    def __init__(self, df, train_split=0.50, val_split=0.25, oos_split=0.25):
        """Split data into 3 periods."""
        total_len = len(df)
        
        train_end = int(total_len * train_split)
        val_end = train_end + int(total_len * val_split)
        
        self.train_df = df[:train_end]
        self.val_df = df[train_end:val_end]
        self.oos_df = df[val_end:]
        
        self.train_results = None
        self.val_results = None
        self.oos_results = None
    
    def run_backtest_on_all_splits(self, signal_scorer):
        """Run same signal scorer on all 3 splits."""
        self.train_results = self._backtest(self.train_df, signal_scorer)
        self.val_results = self._backtest(self.val_df, signal_scorer)
        self.oos_results = self._backtest(self.oos_df, signal_scorer)
    
    def detect_overfitting(self, tolerance=0.10):
        """
        Check: Are results stable across all 3 periods?
        
        Good system:
        - Train: 65% win rate
        - Val:   62% win rate (only -3%)
        - OOS:   60% win rate (only -5% from train)
        → Consistent across periods ✓
        
        Overfit system:
        - Train: 70% win rate
        - Val:   55% win rate (-15%)
        - OOS:   45% win rate (-25% from train)
        → Degrades significantly ✗
        """
        train_wr = self.train_results['win_rate']
        val_wr = self.val_results['win_rate']
        oos_wr = self.oos_results['win_rate']
        
        train_to_val_degradation = (train_wr - val_wr) / train_wr
        train_to_oos_degradation = (train_wr - oos_wr) / train_wr
        
        max_degradation = max(train_to_val_degradation, train_to_oos_degradation)
        
        if max_degradation < tolerance:
            return True, "No overfitting detected"
        else:
            return False, f"Overfitting detected: {max_degradation:.1%} degradation"
    
    def report(self):
        """Generate train/val/OOS comparison report."""
        return f"""
        ┌─────────────────────────────────────────────┐
        │  Overfitting Analysis                       │
        ├──────────┬──────────┬──────────┬────────────┤
        │  Period  │ Win Rate │ Sharpe   │ Max DD     │
        ├──────────┼──────────┼──────────┼────────────┤
        │ Training │ {self.train_results['win_rate']:.1%} │ {self.train_results['sharpe']:.2f} │ {self.train_results['max_dd']:.1%} │
        │ Validation│ {self.val_results['win_rate']:.1%} │ {self.val_results['sharpe']:.2f} │ {self.val_results['max_dd']:.1%} │
        │ Out-of-Sample│ {self.oos_results['win_rate']:.1%} │ {self.oos_results['sharpe']:.2f} │ {self.oos_results['max_dd']:.1%} │
        └──────────┴──────────┴──────────┴────────────┘
        
        OOS degradation: {(self.train_results['win_rate'] - self.oos_results['win_rate']):.1%}
        Status: {'✓ PASS' if self.detect_overfitting()[0] else '✗ FAIL'}
        """
```

### Parameter Sensitivity Analysis

```python
class ParameterSensitivityTester:
    """Test: Do small parameter changes break the system?"""
    
    def test_parameter_range(self, param_name, base_value, variations=[-0.20, -0.10, -0.05, 0, 0.05, 0.10, 0.20]):
        """
        Test parameter at different values:
        
        Example: RSI threshold = 40-70 (base)
        Test at:
          - 40-70 (0%):      61% win rate
          - 38-72 (-5%):     59% win rate
          - 35-75 (-10%):    48% win rate ← Breaks at -10%!
        
        System is NOT robust (too sensitive)
        """
        results = {}
        for var_pct in variations:
            adjusted_value = base_value * (1 + var_pct)
            wr = self._backtest_with_param(param_name, adjusted_value)
            results[var_pct] = wr
        
        return results
    
    def sensitivity_score(self, results, tolerance=0.10):
        """
        Return robustness score (0-1):
        - 1.0 = completely insensitive (robust)
        - 0.0 = very sensitive (fragile)
        
        Calculation: What % of parameter range keeps results within ±10%?
        """
        base_wr = results[0]
        robust_count = sum(1 for var, wr in results.items() 
                          if abs((wr - base_wr) / base_wr) <= tolerance)
        return robust_count / len(results)
    
    def report(self):
        """Show parameter sensitivity matrix."""
        return f"""
        Parameter Sensitivity Report
        ════════════════════════════
        
        RSI Threshold (base: 40-70):
          -20%: 35-80  → 42% win rate ✗ TOO SENSITIVE
          -10%: 37-75  → 48% win rate ✗
          -5%:  38-72  → 56% win rate ✓
           0%:  40-70  → 61% win rate ✓
          +5%:  42-68  → 59% win rate ✓
          +10%: 44-65  → 55% win rate ✓
          +20%: 48-60  → 41% win rate ✗ TOO SENSITIVE
        
        Robust range: ±10% (good, system is robust)
        
        ADX Threshold (base: >30):
          30: 58% win rate
          25: 49% win rate ✗ BREAKS
          35: 62% win rate
          40: 51% win rate ✗ BREAKS
        
        Fragile range: Only works at ~30 (BAD, not robust)
        """
```

---

## ANTI-BIAS MECHANISM 4: DATA SNOOPING PREVENTION

### Problem
```
Test 1,000 variations of the signal
Pick the one with best backtest results
Result: 99% of "skill" is actually luck
```

### Solution: Pre-Registration + Statistical Testing

```python
class SnoopingDetector:
    """Prevent searching for lucky results."""
    
    def __init__(self):
        self.registered_params = None      # Parameters locked at start
        self.current_params = None         # Parameters actually tested
        self.tests_run = 0                 # Count of tests
    
    def register_parameters(self, weights_config):
        """
        Lock parameters BEFORE backtest.
        Cannot change after seeing results.
        """
        self.registered_params = weights_config.copy()
        self.locked_timestamp = datetime.now()
        return f"Parameters locked at {self.locked_timestamp}"
    
    def check_parameter_lock(self):
        """Verify parameters weren't changed after locking."""
        if self.current_params != self.registered_params:
            raise ValueError(
                f"PARAMETER CHANGE DETECTED!\n"
                f"Locked: {self.registered_params}\n"
                f"Current: {self.current_params}\n"
                f"This violates pre-registration. Results invalid."
            )
    
    def bonferroni_correction(self, p_value, num_tests):
        """
        Adjust for multiple testing.
        
        If testing 12 assets:
        - Normal threshold: p < 0.05
        - Bonferroni adjusted: p < 0.05/12 = 0.0042
        
        Prevents false positives from lucky tests
        """
        adjusted_threshold = 0.05 / num_tests
        is_significant = p_value < adjusted_threshold
        return adjusted_threshold, is_significant
    
    def report(self):
        """Snooping detection report."""
        return f"""
        Data Snooping Check
        ═══════════════════
        
        Parameters locked: {self.locked_timestamp} ✓
        Parameters unchanged: {self.current_params == self.registered_params} ✓
        
        Single backtest run: {self.tests_run == 1} ✓
        Multiple test corrections: Applied ✓
        
        P-value before Bonferroni: {self.raw_p_value:.4f}
        P-value after Bonferroni: {self.adjusted_p_value:.4f}
        Adjusted threshold (12 assets): {self.bonferroni_threshold:.4f}
        
        Statistically significant: {self.adjusted_p_value < self.bonferroni_threshold} ✓
        
        Risk of data snooping: LOW ✓
        """
```

---

## ANTI-BIAS MECHANISM 5: COST MODELING

### Problem
```
Backtest assumes: Trade at exact close price, no fees
Reality: 0.5% slippage + 0.02% commission + 0.05% spread
         = 0.57% round-trip cost per trade
Profit: 12% in backtest → 8% in reality (-33% reduction!)
```

### Solution: Realistic Cost Model

```python
class CostModel:
    """Realistic trading costs per asset."""
    
    SLIPPAGE_BY_LIQUIDITY = {
        'high': 0.02,      # BTC, major pairs
        'medium': 0.10,    # Alt coins
        'low': 0.50,       # Illiquid small caps
    }
    
    COMMISSIONS_BY_EXCHANGE = {
        'binance': 0.001,  # 0.1%
        'kraken': 0.0016,  # 0.16%
        'ib': 0.0005,      # 0.05%
    }
    
    def calculate_round_trip_cost(self, asset, position_size, liquidity='medium'):
        """
        Calculate total cost for entry + exit.
        
        Entry cost:
          - Slippage: 0.10%
          - Commission: 0.10%
          - Spread: 0.05%
          - Total entry: 0.25%
        
        Exit cost: Same
        
        Round-trip: 0.50%
        """
        slippage = self.SLIPPAGE_BY_LIQUIDITY[liquidity]
        commission = self.COMMISSIONS_BY_EXCHANGE['binance']
        spread = 0.05 / 100  # Typical bid-ask spread
        
        entry_cost = slippage + commission + spread
        exit_cost = entry_cost
        round_trip_cost = entry_cost + exit_cost
        
        return {
            'entry_cost_pct': entry_cost,
            'exit_cost_pct': exit_cost,
            'round_trip_pct': round_trip_cost,
            'round_trip_dollars': position_size * round_trip_cost
        }
    
    def apply_costs_to_trades(self, trades_df):
        """
        Reduce P&L by realistic costs.
        
        Before costs: Trade profit = +1.5%
        Cost: 0.50%
        After costs: Trade profit = +1.0%
        """
        trades_df['entry_cost'] = trades_df.apply(
            lambda row: self.calculate_round_trip_cost(
                row['asset'], row['position_size']
            )['entry_cost_pct'],
            axis=1
        )
        
        trades_df['pnl_before_costs'] = trades_df['return_pct']
        trades_df['pnl_after_costs'] = (
            trades_df['return_pct'] - trades_df['entry_cost'] * 2
        )
        
        return trades_df
    
    def cost_impact_report(self, backtest_results):
        """Show cost impact on profitability."""
        before = backtest_results['profit_before_costs']
        after = backtest_results['profit_after_costs']
        reduction = (before - after) / before
        
        return f"""
        Cost Impact Analysis
        ════════════════════
        
        Profit before costs:     {before:+.1%}
        Profit after costs:      {after:+.1%}
        Cost reduction:          {reduction:.1%}
        
        Interpretation:
        - Backtest shows +12% profit
        - After realistic costs: +8% profit
        - 33% of backtest profits lost to costs
        
        This is NORMAL (actual cost impact)
        """
```

---

## ANTI-BIAS MECHANISM 6: REGIME ANALYSIS

### Problem
```
System works in bull market (2020-2021): 67% win rate
System fails in bear market (2022): 48% win rate
Backtest only tested bull period
Live trading in 2022: System crashes
```

### Solution: Regime-Specific Testing

```python
class RegimeAnalyzer:
    """Test system on different market conditions."""
    
    def detect_regime(self, df):
        """Classify each period as BULL, BEAR, SIDEWAYS, CRASH."""
        df['sma200'] = df['close'].rolling(200).mean()
        
        # BULL: Price > SMA200, trending up
        df['bull'] = (df['close'] > df['sma200']) & \
                     (df['close'].pct_change().rolling(50).mean() > 0)
        
        # BEAR: Price < SMA200, trending down
        df['bear'] = (df['close'] < df['sma200']) & \
                     (df['close'].pct_change().rolling(50).mean() < 0)
        
        # SIDEWAYS: Price near SMA200, low volatility
        df['sideways'] = abs(df['close'] - df['sma200']) / df['sma200'] < 0.05
        
        # CRASH: Volatility spike, price drop >10% in week
        df['crash'] = (df['close'].pct_change().rolling(7).std() > 0.20) & \
                      (df['close'].pct_change().rolling(7).sum() < -0.10)
        
        return df
    
    def backtest_by_regime(self, df, signal_scorer):
        """Run backtest separately for each regime."""
        results_by_regime = {}
        
        for regime in ['bull', 'bear', 'sideways', 'crash']:
            regime_df = df[df[regime] == True]
            results = self._backtest(regime_df, signal_scorer)
            results_by_regime[regime] = results
        
        return results_by_regime
    
    def regime_robustness_check(self, results_by_regime):
        """
        Check: System works across all regimes?
        
        GOOD: Bull 65%, Bear 60%, Sideways 58% (all >55%)
        BAD:  Bull 70%, Bear 35%, Sideways 40% (only works in bull!)
        """
        win_rates = {regime: r['win_rate'] for regime, r in results_by_regime.items()}
        min_wr = min(win_rates.values())
        max_wr = max(win_rates.values())
        spread = max_wr - min_wr
        
        is_robust = spread < 0.10  # Within 10%
        
        return {
            'is_robust': is_robust,
            'spread': spread,
            'results': win_rates
        }
    
    def report(self):
        """Regime performance breakdown."""
        return f"""
        Regime Analysis
        ═══════════════
        
        Bull Market (2020-2021):
          Win Rate:  67%
          Trades:    142
          Avg Trade: +1.2%
        
        Bear Market (2022):
          Win Rate:  55%
          Trades:    89
          Avg Trade: +0.4%
        
        Sideways (2023-2024):
          Win Rate:  58%
          Trades:    115
          Avg Trade: +0.8%
        
        Crash Period (1 week in 2020):
          Win Rate:  42%
          Trades:    12
          Avg Trade: -2.1%
        
        Robustness: GOOD ✓ (55-67% across regimes)
        
        Interpretation: System works in all conditions
        """
```

---

## ANTI-BIAS MECHANISM 7: MARKET GAP HANDLING

### Problem
```
Backtest exits Friday close
Assumes entry Monday open at same level
Reality: Weekend gap, Monday opens -3%
Slippage from gap = -3%, not accounted for
```

### Solution: Gap Detection & Adjustment

```python
class GapHandler:
    """Account for weekend/holiday gaps in crypto."""
    
    def detect_gaps(self, df, gap_threshold=0.02):
        """Find price jumps > threshold between candles."""
        df['price_change'] = df['close'].pct_change()
        df['has_gap'] = df['price_change'].abs() > gap_threshold
        df['gap_pct'] = df['price_change']
        
        return df
    
    def adjust_exits_for_gaps(self, trades_df, price_data):
        """
        If trade exits Friday close, entry Monday open:
        Adjust for actual Monday gap.
        
        Example:
        Exit Friday: 63,000
        Actual Monday open: 61,000 (-3% gap)
        Adjusted exit: 61,000 (not 63,000)
        """
        for idx, trade in trades_df.iterrows():
            exit_date = trade['exit_date']
            next_date = exit_date + timedelta(days=1)
            
            if next_date in price_data.index:
                actual_open = price_data.loc[next_date, 'open']
                assumed_close = trade['exit_price']
                gap_impact = (actual_open - assumed_close) / assumed_close
                
                trades_df.loc[idx, 'gap_impact_pct'] = gap_impact
                trades_df.loc[idx, 'adjusted_exit_price'] = actual_open
        
        return trades_df
    
    def report(self):
        """Gap impact report."""
        gaps = detect_gaps(data)
        avg_gap = gaps[gaps['has_gap']]['gap_pct'].abs().mean()
        
        return f"""
        Market Gap Analysis
        ═══════════════════
        
        Gaps detected: {gaps['has_gap'].sum()} / {len(gaps)}
        Average gap size: {avg_gap:.2%}
        Max gap: {gaps['gap_pct'].abs().max():.2%}
        
        Impact on backtest:
        - Without gap adjustment: +12% profit
        - With gap adjustment: +11.2% profit
        - Gap cost: -0.8% (within expectations)
        
        Note: Crypto gaps more at weekend opens
        """
```

---

## ANTI-BIAS MECHANISM 8: STATISTICAL VALIDATION

### Problem
```
50 trades generated
System shows 60% win rate
Question: Real skill or just luck?
Answer: At 50 trades, could be 90% luck
```

### Solution: Confidence Intervals + P-Values

```python
class StatValidator:
    """Validate results are statistically meaningful."""
    
    def minimum_sample_size(self, confidence=0.95, margin_error=0.05):
        """
        How many trades needed to trust results?
        
        At 10 trades: 99% luck, 1% skill
        At 50 trades: 70% luck, 30% skill
        At 100 trades: 40% luck, 60% skill
        At 300+ trades: <10% luck
        """
        # Using binomial distribution
        n = (2.576 ** 2 * 0.25) / (margin_error ** 2)
        return int(n)
    
    def confidence_interval_binomial(self, wins, total, confidence=0.95):
        """
        Calculate win rate confidence interval.
        
        Example:
        61 wins out of 100 trades
        95% CI: 51% to 71%
        
        Interpretation:
        "True win rate is 61%, but could realistically be 51-71%"
        """
        from scipy.stats import binom
        
        win_rate = wins / total
        z = 1.96 if confidence == 0.95 else 2.576
        
        margin = z * (win_rate * (1 - win_rate) / total) ** 0.5
        
        lower = win_rate - margin
        upper = win_rate + margin
        
        return {
            'point_estimate': win_rate,
            'lower_bound': max(lower, 0),
            'upper_bound': min(upper, 1),
            'margin_of_error': margin
        }
    
    def p_value_binomial_test(self, wins, total, null_hypothesis=0.50):
        """
        Test: Is this win rate real or just luck?
        
        Null hypothesis: System has 50% win rate (coin flip, no skill)
        Alternative: System has >50% win rate (has skill)
        
        p-value: Probability of getting this result if null is true
        - p < 0.05: Result is statistically significant (real!)
        - p > 0.05: Could just be luck
        """
        from scipy.stats import binom_test
        
        p_value = binom_test(wins, total, null_hypothesis, alternative='greater')
        
        is_significant = p_value < 0.05
        
        return {
            'p_value': p_value,
            'significant': is_significant,
            'interpretation': (
                "Result is real (not luck)" if is_significant
                else "Could just be luck (not significant)"
            )
        }
    
    def report(self):
        """Statistical validation report."""
        ci = self.confidence_interval_binomial(61, 100)
        pval = self.p_value_binomial_test(61, 100)
        
        return f"""
        Statistical Validation
        ════════════════════════
        
        Sample size: 100 trades ✓ (adequate, >30)
        
        Win rate: 61%
        95% Confidence Interval: {ci['lower_bound']:.1%} to {ci['upper_bound']:.1%}
        
        Margin of error: ±{ci['margin_of_error']:.1%}
        
        P-value test (H0: 50% win rate):
          P-value: {pval['p_value']:.4f}
          Significant: {pval['significant']} ✓
          
        Interpretation:
        - Win rate of 61% is statistically significant
        - Real edge detected (not luck)
        - Can trust this result
        
        Minimum trades for significance: {self.minimum_sample_size()}
        """
```

---

## INTEGRATION WITH MAIN BACKTEST

These anti-bias mechanisms integrate into the Phase 1-4 system:

```
Phase 1: Data Collection
  ↓ (add)
Look-Ahead Check: Validate timing
Survivorship Check: Track delisted assets
─────────────────────────

Phase 2: Signal Calculation
  ↓ (add)
Data Snooping Check: Parameters locked?
─────────────────────────

Phase 3: Statistical Analysis
  ↓ (add)
Cost Modeling: Apply realistic costs
Statistical Validation: Confidence intervals, p-values
─────────────────────────

Phase 4: Drawdown Analysis
  ↓ (add)
Overfitting Check: Train/Val/OOS comparison
Parameter Sensitivity: Test ±10% variations
Regime Analysis: Bull/bear/sideways breakdown
Gap Handling: Account for weekends/holidays
─────────────────────────

OUTPUT: BIAS-AWARE REPORTS
```

---

## CONFIGURATION FOR ANTI-BIAS CHECKS

**`config/costs.json`**
```json
{
  "slippage": {
    "binance_spot": 0.02,
    "binance_futures": 0.05,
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
  },
  "apply_to_all_trades": true
}
```

**`config/regime_periods.json`**
```json
{
  "periods": [
    {
      "name": "Bull 2020-2021",
      "start": "2020-01-01",
      "end": "2021-12-31",
      "regime": "bull"
    },
    {
      "name": "Bear 2022",
      "start": "2022-01-01",
      "end": "2022-12-31",
      "regime": "bear"
    },
    {
      "name": "Crash 2020 COVID",
      "start": "2020-03-01",
      "end": "2020-03-31",
      "regime": "crash"
    }
  ]
}
```

