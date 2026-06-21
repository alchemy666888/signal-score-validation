# SIGNAL SCORE VALIDATION SYSTEM — Tasks

## Development Roadmap

**Total Effort:** ~17 hours over 3-4 days  
**Recommended Velocity:** 8-10 story points per day

---

## EPIC 1: PROJECT SETUP (2 hours)

### Task 1.1: Initialize Project Structure
**Status:** 🟦 TODO  
**Story Points:** 1  
**Time Estimate:** 30 min  
**Assigned To:** Developer  
**Dependency:** None  

**Description:**
Create directory structure and scaffolding:
```
signal_validator/
├── main.py
├── config.py
├── src/
│   ├── __init__.py
│   ├── fetch_data.py
│   ├── indicators.py
│   ├── signal_score.py
│   ├── regime_detector.py
│   ├── backtest.py
│   └── reporter.py
├── config/
│   ├── weights.json
│   └── assets.json
├── data/
│   ├── raw/
│   ├── processed/
│   └── cache/
├── reports/
├── requirements.txt
└── README.md
```

**Acceptance Criteria:**
- [ ] All directories created
- [ ] All .py files exist with basic imports
- [ ] `requirements.txt` lists: pandas, numpy, requests, ta-lib (or pandas-ta)

**Notes:**
- Use Python 3.9+ venv for isolation
- Install dependencies: `pip install -r requirements.txt`

---

### Task 1.2: Create Configuration Files
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 30 min  
**Assigned To:** Developer  
**Dependency:** Task 1.1  

**Description:**
Create `config/weights.json` with default values and `config/assets.json`.

**`config/weights.json`:**
```json
{
  "signal_score_weights": {
    "trend": 0.30,
    "momentum": 0.25,
    "volatility": 0.20,
    "volume": 0.15,
    "regime_fit": 0.10
  },
  "zone_thresholds": {
    "enter_min": 65,
    "prepare_min": 50,
    "prepare_max": 64
  },
  "backtest_params": {
    "starting_capital": 2000,
    "risk_per_trade": 50,
    "max_positions": 4,
    "risk_free_rate_annual": 0.04
  }
}
```

**`config/assets.json`:**
```json
{
  "assets": [
    "BTCUSDT", "ETHUSDT", "HYPEUSDT", "ZECUSDT",
    "XAUUSD", "CLUSD", "EURUSD",
    "NVDAUSDT", "MUUSDT", "SPCXUSDT", "SNDKUSDT", "INTCUSDT", "MRVLUSDT"
  ],
  "binance_interval": "4h",
  "lookback_months": 12
}
```

**`config.py`:**
```python
import json
import os

def load_config():
    weights = json.load(open('config/weights.json'))
    assets = json.load(open('config/assets.json'))
    return {'weights': weights, 'assets': assets}

def load_weights():
    return load_config()['weights']

def load_assets():
    return load_config()['assets']['assets']
```

**Acceptance Criteria:**
- [ ] Both JSON files created and valid
- [ ] `config.py` can load without errors
- [ ] Weights sum to 1.0 (30+25+20+15+10 = 100)
- [ ] Asset list has 12-13 items

---

## EPIC 2: PHASE 1 — DATA COLLECTION (4 hours)

### Task 2.1: Implement Binance API Data Fetcher
**Status:** 🟦 TODO  
**Story Points:** 3  
**Time Estimate:** 90 min  
**Assigned To:** Developer  
**Dependency:** Task 1.1, 1.2  

**File:** `src/fetch_data.py`

**Description:**
Fetch 12 months of 4H OHLCV candles from Binance public API for all assets.

**Key Functions:**
```python
def fetch_binance_klines(symbol, interval='4h', months=12):
    """
    Fetch klines from Binance.
    
    Args:
        symbol (str): e.g., 'BTCUSDT'
        interval (str): '4h'
        months (int): Lookback period
    
    Returns:
        list of candles: [timestamp, open, high, low, close, volume]
    """
    # Use Binance API: https://api.binance.com/api/v3/klines
    # Parameters: symbol, interval, startTime, endTime, limit (max 1000)
    # Handle pagination for long history
    # Add error handling for rate limits (backoff)
    pass

def download_all_assets(asset_list, interval='4h', months=12, cache_dir='data/cache'):
    """
    Download candles for all assets in config.
    Return dict of {asset: dataframe}
    """
    pass

def validate_data(df):
    """
    Check for gaps, nulls, invalid prices.
    Return (is_valid, error_msg)
    """
    pass
```

**Implementation Notes:**
- Use `requests` library for API calls
- Parse timestamps as datetime
- Sort by timestamp ascending
- Cache downloaded data to avoid re-fetching
- Log progress (e.g., "Fetching BTCUSDT... done (1000 candles)")

**Acceptance Criteria:**
- [ ] Fetch 12 months of data for 1 asset (e.g., BTCUSDT)
- [ ] Handle Binance pagination (limit 1000 per request)
- [ ] Validate no gaps in timestamps (should be every 4 hours)
- [ ] Cache to CSV in `data/raw/{asset}_4h.csv`
- [ ] Handle API errors gracefully (retry, backoff)
- [ ] Verify all 12 assets can be fetched (skip if not on Binance)

**Testing:**
```python
# Smoke test
data = fetch_binance_klines('BTCUSDT', '4h', months=12)
assert len(data) > 1000, "Should have >1000 candles"
assert all('timestamp' in c for c in data), "All candles should have timestamp"
```

---

### Task 2.2: Create Data Loader & Validator
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 45 min  
**Assigned To:** Developer  
**Dependency:** Task 2.1  

**File:** `src/fetch_data.py` (continued)

**Description:**
Load downloaded CSVs into pandas DataFrames and validate completeness.

**Key Functions:**
```python
def load_raw_data(asset, data_dir='data/raw'):
    """Load CSV for asset, return DataFrame."""
    pass

def validate_completeness(df):
    """
    Check:
    - No NaN values
    - No duplicate timestamps
    - Timestamps are consecutive (4H intervals)
    - Price columns > 0
    - Volume > 0
    
    Return (is_valid, num_gaps, num_nulls)
    """
    pass

def fill_gaps(df, max_gap_hours=4):
    """
    If gaps exist, interpolate or drop.
    Return cleaned DataFrame.
    """
    pass
```

**Acceptance Criteria:**
- [ ] Load all 12 asset CSVs without error
- [ ] Detect gaps in timestamp sequences
- [ ] Report any NaN or zero values
- [ ] Return cleaned, validated DataFrame
- [ ] Generate validation report (pass/fail for each asset)

**Testing:**
```python
df = load_raw_data('BTCUSDT')
is_valid, gaps, nulls = validate_completeness(df)
assert is_valid, f"Validation failed: {gaps} gaps, {nulls} nulls"
```

---

## EPIC 3: PHASE 2 — SIGNAL CALCULATION (5 hours)

### Task 3.1: Implement Technical Indicator Calculations
**Status:** 🟦 TODO  
**Story Points:** 4  
**Time Estimate:** 120 min  
**Assigned To:** Developer  
**Dependency:** Task 2.2  

**File:** `src/indicators.py`

**Description:**
Calculate all required technical indicators for each candle.

**Key Functions:**
```python
def calculate_ema(df, period):
    """Calculate exponential moving average."""
    return df['close'].ewm(span=period, adjust=False).mean()

def calculate_rsi(df, period=14):
    """Calculate RSI (Relative Strength Index)."""
    pass

def calculate_macd(df, fast=12, slow=26, signal=9):
    """
    Calculate MACD, signal line, histogram.
    Return DataFrame with macd, signal, histogram columns.
    """
    pass

def calculate_adx(df, period=14):
    """
    Calculate ADX (Average Directional Index).
    Return Series of ADX values.
    """
    pass

def calculate_bollinger_bands(df, period=20, std_dev=2):
    """
    Calculate Bollinger Bands (upper, middle, lower).
    Return DataFrame with bb_upper, bb_middle, bb_lower.
    """
    pass

def calculate_atr(df, period=14):
    """Calculate Average True Range."""
    pass

def calculate_all_indicators(df):
    """
    Apply all indicators to DataFrame.
    Return enriched DataFrame with all indicator columns.
    """
    pass
```

**Implementation Notes:**
- Use `pandas-ta` or `ta-lib` for efficiency
- Handle lookback requirements:
  - EMA needs ≥20 candles before valid
  - RSI needs ≥14 candles
  - MACD needs ≥26 candles
- First rows will have NaN; drop them later
- Calculate volume SMA20 for volume comparison

**Acceptance Criteria:**
- [ ] All 6 indicator types calculated
- [ ] No NaN values after lookback period
- [ ] Indicators match expected ranges (RSI 0-100, ADX 0-100, etc.)
- [ ] Test on BTCUSDT: verify EMA20 < price < EMA50 for some rows
- [ ] Performance: calculate all indicators for 1000 candles in <1 second

**Testing:**
```python
df = pd.read_csv('data/raw/BTCUSDT_4h.csv')
df = calculate_all_indicators(df)
assert 'ema20' in df.columns
assert not df['ema20'].isna().any()
assert df['rsi14'].min() >= 0 and df['rsi14'].max() <= 100
```

---

### Task 3.2: Implement Regime Detection
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 45 min  
**Assigned To:** Developer  
**Dependency:** Task 3.1  

**File:** `src/regime_detector.py`

**Description:**
Classify each candle into a trading regime.

**Key Functions:**
```python
def detect_regime(row):
    """
    Classify single candle into regime.
    
    Regimes:
    - TRENDING_UP: price > ema20 > ema50, adx > 30
    - TRENDING_DOWN: price < ema20 < ema50, adx > 30
    - RANGING: adx < 25, bb_width < 10%
    - VOLATILE: adx < 30, bb_width > 15%
    - MIXED: everything else
    
    Return regime string.
    """
    pass

def add_regime_to_df(df):
    """Apply detect_regime() to all rows."""
    df['regime'] = df.apply(detect_regime, axis=1)
    return df
```

**Acceptance Criteria:**
- [ ] All 5 regime types applied correctly
- [ ] No regime classification errors
- [ ] Test: TRENDING_UP rows have price > ema20 > ema50
- [ ] Test: RANGING rows have adx < 25
- [ ] Distribution reasonable (not all one regime)

---

### Task 3.3: Implement Signal Score Calculation
**Status:** 🟦 TODO  
**Story Points:** 3  
**Time Estimate:** 90 min  
**Assigned To:** Developer  
**Dependency:** Task 3.1, 3.2  

**File:** `src/signal_score.py`

**Description:**
Calculate composite signal score (0-100) and classify into zones.

**Key Functions:**
```python
def trend_component(row):
    """0-30 points: EMA alignment."""
    pass

def momentum_component(row):
    """0-25 points: RSI + MACD."""
    pass

def volatility_component(row):
    """0-20 points: ADX level."""
    pass

def volume_component(row):
    """0-15 points: Volume spike."""
    pass

def regime_fit_component(row):
    """0-10 points: Strategy-regime match."""
    pass

def calculate_signal_score(row):
    """Sum all components, cap at 100."""
    trend = trend_component(row)
    momentum = momentum_component(row)
    volatility = volatility_component(row)
    volume = volume_component(row)
    regime_fit = regime_fit_component(row)
    
    total = trend + momentum + volatility + volume + regime_fit
    return min(total, 100)

def classify_zone(signal_score):
    """Return 'ENTER', 'PREPARE', or 'NO_TRADE'."""
    pass

def add_signal_scores_to_df(df, weights_config):
    """
    Apply signal scoring to all rows.
    Return DataFrame with columns:
    - trend_component, momentum_component, volatility_component,
      volume_component, regime_component, signal_score, zone
    """
    pass
```

**Implementation Notes:**
- Load weights from `config/weights.json`
- Each component scored independently
- Weights apply to final decision, not individual components
- Zone classification is threshold-based, not weighted

**Acceptance Criteria:**
- [ ] Signal scores range 0-100
- [ ] ENTER zone has 10-30% of all signals
- [ ] PREPARE zone has 20-40% of all signals
- [ ] NO_TRADE zone has 30-50% of all signals
- [ ] Zone distribution reasonable (not extreme skew)
- [ ] Component scores sum correctly

**Testing:**
```python
df = calculate_signal_score(df, weights)
assert df['signal_score'].min() >= 0
assert df['signal_score'].max() <= 100
assert df['zone'].isin(['ENTER', 'PREPARE', 'NO_TRADE']).all()
```

---

### Task 3.4: Calculate Forward-Looking Returns
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 45 min  
**Assigned To:** Developer  
**Dependency:** Task 3.3  

**File:** `src/signal_score.py` (continued)

**Description:**
Calculate what the next 4H and next 24H price will be, to validate signal effectiveness.

**Key Functions:**
```python
def calculate_forward_returns(df):
    """
    For each row, calculate:
    - next_4h_price (shift -1)
    - next_24h_price (shift -6, since 6 × 4H = 24H)
    - next_4h_return = (next_4h_price / current_close) - 1
    - next_24h_return = (next_24h_price / current_close) - 1
    
    Drop last 6 rows (no forward data).
    """
    pass
```

**Acceptance Criteria:**
- [ ] Forward returns calculated correctly
- [ ] Returns in decimal format (0.001 = +0.1%)
- [ ] Last 6 rows removed (insufficient forward data)
- [ ] Returns can be positive or negative

---

### Task 3.5: Export Enriched Data
**Status:** 🟦 TODO  
**Story Points:** 1  
**Time Estimate:** 30 min  
**Assigned To:** Developer  
**Dependency:** Task 3.4  

**File:** `src/signal_score.py` (continued)

**Description:**
Export enriched DataFrame (with all indicators, scores, returns) as CSV.

**Key Functions:**
```python
def export_enriched_data(df, asset, output_dir='data/processed'):
    """
    Save DataFrame to CSV:
    data/processed/{asset}_4h_enriched.csv
    
    Include all columns:
    - timestamp, asset, close
    - All indicators (ema20, ema50, rsi14, macd, etc.)
    - All score components (trend_component, etc.)
    - signal_score, zone
    - next_4h_return, next_24h_return
    """
    pass
```

**Acceptance Criteria:**
- [ ] CSV created for each asset
- [ ] All columns present and non-null
- [ ] File size reasonable (~500KB per asset)
- [ ] Can be loaded back as DataFrame

---

## EPIC 4: PHASE 3 — STATISTICAL ANALYSIS (3 hours)

### Task 4.1: Implement Win Rate & Performance Analysis
**Status:** 🟦 TODO  
**Story Points:** 3  
**Time Estimate:** 90 min  
**Assigned To:** Developer  
**Dependency:** Task 3.5  

**File:** `src/backtest.py`

**Description:**
Analyze signal effectiveness: win rates, profit factors, Sharpe ratios.

**Key Functions:**
```python
def analyze_by_zone(df):
    """
    Group by zone (ENTER, PREPARE, NO_TRADE).
    Calculate metrics:
    
    For each zone:
    - total_signals
    - profitable_signals (next_4h_return > 0)
    - win_rate = profitable / total
    - avg_win = mean of positive returns
    - avg_loss = mean of negative returns
    - profit_factor = sum(wins) / sum(abs(losses))
    
    Return dict of {zone: {metrics}}
    """
    pass

def analyze_by_asset(df):
    """Group by asset, calculate same metrics."""
    pass

def analyze_by_month(df):
    """Group by month, calculate same metrics."""
    pass

def calculate_sharpe_ratio(returns, risk_free_rate=0.04):
    """
    Sharpe = (avg_return - rf_rate) / std_dev_returns
    
    Annualize:
    - Convert 4H returns to annual: multiply by 252 trading days × 6 (4H per day)
    - Or use daily returns if available
    """
    pass

def generate_statistics_summary(dfs_dict):
    """
    dfs_dict = {asset: df for all assets}
    
    Return aggregated statistics:
    - Overall zone metrics
    - Per-asset metrics
    - Per-month metrics
    - Pass/fail validation
    """
    pass
```

**Acceptance Criteria:**
- [ ] Win rates calculated correctly (>0.5 = profitable, <0.5 = unprofitable)
- [ ] Profit factor calculated (should be >1.0 for profitable system)
- [ ] Sharpe ratio calculated (>0.5 is good)
- [ ] ENTER zone must show >55% win rate
- [ ] PREPARE zone between ENTER and NO_TRADE
- [ ] NO_TRADE zone near 50% (no edge)
- [ ] Per-asset analysis shows consistency

**Testing:**
```python
stats = analyze_by_zone(df)
assert stats['ENTER']['win_rate'] > 0.55, "ENTER zone should have >55% win rate"
assert stats['PREPARE']['win_rate'] < stats['ENTER']['win_rate']
assert abs(stats['NO_TRADE']['win_rate'] - 0.5) < 0.1, "NO_TRADE near 50%"
```

---

### Task 4.2: Implement Validation Checks
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 45 min  
**Assigned To:** Developer  
**Dependency:** Task 4.1  

**File:** `src/backtest.py` (continued)

**Description:**
Check if backtest results pass validation criteria.

**Key Functions:**
```python
def validate_results(stats):
    """
    Check pass/fail criteria:
    
    ✅ PASS if:
    □ ENTER zone win rate > 60%
    □ PREPARE zone win rate 55-59%
    □ NO_TRADE zone win rate ≈ 50%
    □ Profit factor > 1.5
    □ Sharpe ratio > 0.5
    □ Results consistent across 8+ assets
    □ Results consistent across 8+ months
    
    Return {metric: (is_pass, actual_value, threshold)}
    """
    pass

def generate_validation_report(validation_results):
    """Print formatted report with ✅/❌."""
    pass
```

**Acceptance Criteria:**
- [ ] All validation checks implemented
- [ ] Report shows clear pass/fail for each criterion
- [ ] Human-readable output

---

### Task 4.3: Implement HTML & CSV Report Generation
**Status:** 🟦 TODO  
**Story Points:** 3  
**Time Estimate:** 90 min  
**Assigned To:** Developer  
**Dependency:** Task 4.2  

**File:** `src/reporter.py`

**Description:**
Generate HTML summary report and CSV export of statistics.

**Key Functions:**
```python
def generate_html_report(stats, validation_results, output_file='reports/backtest_summary.html'):
    """
    Create HTML report with:
    - Title & date
    - Summary statistics table
    - Zone performance (ENTER vs PREPARE vs NO_TRADE)
    - Per-asset breakdown
    - Validation checklist
    - Visual charts (bar chart for win rates, line chart for Sharpe)
    
    Return path to generated file.
    """
    pass

def export_statistics_csv(stats, output_file='reports/statistics.csv'):
    """
    Export to CSV format:
    metric, enter_zone, prepare_zone, no_trade_zone, overall
    """
    pass
```

**HTML Report Should Include:**
- Summary header (dates, assets analyzed, total candles)
- Key metrics table (win rate, profit factor, Sharpe ratio)
- Zone comparison bar chart
- Per-asset performance table
- Validation checklist (✅/❌)
- Interpretation guide ("What this means...")

**Acceptance Criteria:**
- [ ] HTML report renders correctly in browser
- [ ] All statistics displayed
- [ ] Charts are readable
- [ ] CSV file has proper headers and formatting
- [ ] Reports generated in <5 seconds

---

## EPIC 5: PHASE 4 — DRAWDOWN ANALYSIS (3 hours)

### Task 5.1: Implement Backtest Simulation
**Status:** 🟦 TODO  
**Story Points:** 4  
**Time Estimate:** 120 min  
**Assigned To:** Developer  
**Dependency:** Task 4.3  

**File:** `src/backtest.py` (continued)

**Description:**
Simulate a live trading account using historical signal scores.

**Key Functions:**
```python
class BacktestAccount:
    """Simulate trading account with position tracking."""
    
    def __init__(self, starting_capital=2000, risk_per_trade=50):
        self.balance = starting_capital
        self.trades = []
        self.peak_balance = starting_capital
        self.peak_date = None
        self.drawdowns = []
    
    def enter_trade(self, date, asset, signal_score, entry_price):
        """Open new position."""
        pass
    
    def exit_trade(self, trade_idx, exit_date, exit_price):
        """Close position, calculate P&L, update balance."""
        pass
    
    def get_max_drawdown(self):
        """Return (max_dd_pct, date_of_max_dd)."""
        pass
    
    def get_longest_losing_streak(self):
        """Return count of consecutive losing trades."""
        pass

def run_backtest(dfs_dict, config):
    """
    dfs_dict = {asset: df with signals and returns}
    
    Strategy:
    1. Iterate chronologically through all candles
    2. When signal_score in ENTER/PREPARE zone:
       - Open position with $50 risk
    3. At next 4H candle:
       - Close position at that candle's close price
       - Record P&L
    4. Track account balance, drawdowns
    
    Return BacktestAccount with full history.
    """
    pass

def generate_trade_log(account, output_file='reports/backtest_trades.csv'):
    """
    Export all trades to CSV:
    trade_id, entry_date, asset, signal_score, zone, entry_price,
    exit_date, exit_price, holding_hours, pnl_dollars, pnl_pct,
    cumulative_balance
    """
    pass
```

**Implementation Notes:**
- Only trade ENTER/PREPARE zones (skip NO_TRADE)
- Risk = $50 per trade (fixed)
- Exit at next 4H candle (hold exactly 4 hours)
- Track peak balance for drawdown calculation
- Allow multiple sequential trades per asset (but different times)

**Acceptance Criteria:**
- [ ] Simulation runs without errors
- [ ] Account balance tracks correctly
- [ ] P&L calculations match manual verification
- [ ] Max drawdown calculated correctly
- [ ] Trade log exported with all trades
- [ ] Cumulative balance shows equity curve

**Testing:**
```python
account = run_backtest(dfs_dict, config)
assert account.balance > 0, "Account should be positive"
assert len(account.trades) > 100, "Should have >100 trades over 12 months"
```

---

### Task 5.2: Calculate Drawdown Metrics
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 45 min  
**Assigned To:** Developer  
**Dependency:** Task 5.1  

**File:** `src/backtest.py` (continued)

**Description:**
Extract drawdown statistics from account.

**Key Functions:**
```python
def calculate_drawdown_metrics(account):
    """
    Return:
    {
        'max_drawdown_pct': 0.139,
        'max_drawdown_date': '2025-09-15',
        'recovery_days': 45,
        'longest_losing_streak': 5,
        'max_consecutive_loss_dollars': 245.50,
        'winning_trades': 342,
        'losing_trades': 156,
        'win_rate': 0.687
    }
    """
    pass
```

**Acceptance Criteria:**
- [ ] Max drawdown < 20% of starting capital
- [ ] Recovery time < 20 trades
- [ ] Losing streak < 6
- [ ] All metrics calculated correctly

---

### Task 5.3: Generate Equity Curve & Charts
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 45 min  
**Assigned To:** Developer  
**Dependency:** Task 5.2  

**File:** `src/reporter.py` (continued)

**Description:**
Create visualizations of backtest results.

**Key Functions:**
```python
def plot_equity_curve(account, output_file='reports/equity_curve.png'):
    """
    Plot account balance over time.
    Mark peak balance and recovery dates.
    """
    pass

def plot_drawdown_chart(account, output_file='reports/drawdown_chart.png'):
    """Plot drawdown percentage over time."""
    pass

def plot_monthly_returns(monthly_stats, output_file='reports/monthly_returns.png'):
    """Bar chart of monthly P&L."""
    pass
```

**Acceptance Criteria:**
- [ ] Charts generated without errors
- [ ] X-axis is dates, Y-axis is balance/drawdown
- [ ] Charts are readable and informative
- [ ] Saved as PNG files

---

## EPIC 6: INTEGRATION & ORCHESTRATION (2 hours)

### Task 6.1: Create Main Orchestration Script
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 45 min  
**Assigned To:** Developer  
**Dependency:** All Phase tasks  

**File:** `main.py`

**Description:**
Single entry point to run all 4 phases end-to-end.

**Key Functions:**
```python
def main():
    """
    Execute all phases:
    
    Phase 1: Download data
    ✓ Fetch 12 months of data for all assets
    ✓ Validate completeness
    ✓ Save to data/raw/
    
    Phase 2: Calculate signals
    ✓ Calculate indicators
    ✓ Detect regimes
    ✓ Score signals
    ✓ Calculate returns
    ✓ Save to data/processed/
    
    Phase 3: Analyze statistics
    ✓ Win rate by zone
    ✓ Profit factor & Sharpe
    ✓ Consistency checks
    ✓ Validation report
    ✓ Save reports/
    
    Phase 4: Simulate backtest
    ✓ Run trading simulation
    ✓ Calculate drawdowns
    ✓ Generate charts
    ✓ Export trade log
    ✓ Save reports/
    
    Print summary: PASS/FAIL
    """
    pass

if __name__ == '__main__':
    main()
```

**Console Output Example:**
```
═══════════════════════════════════════════════════
  SIGNAL SCORE VALIDATOR v1.0
═══════════════════════════════════════════════════

PHASE 1: DATA COLLECTION
  ✓ Fetching BTCUSDT...     1009 candles
  ✓ Fetching ETHUSDT...     1002 candles
  ✓ Fetching HYPEUSDT...    1005 candles
  ...
  ✓ All data validated

PHASE 2: SIGNAL CALCULATION
  ✓ Calculating indicators...
  ✓ Detecting regimes...
  ✓ Computing signal scores...
  ✓ Computing forward returns...
  ✓ Signals exported to data/processed/

PHASE 3: STATISTICAL ANALYSIS
  Zone Performance:
    ENTER (63-100):   68.2% win rate ✓ (target: >60%)
    PREPARE (50-64):  57.1% win rate ✓ (target: 55-59%)
    NO_TRADE (<50):   50.8% win rate ✓ (target: ≈50%)
  
  Overall Metrics:
    Profit Factor:  1.82 ✓ (target: >1.5)
    Sharpe Ratio:   0.68 ✓ (target: >0.5)
    Consistency:    8/13 assets >55% win rate ✓

PHASE 4: BACKTEST SIMULATION
  Account: $2,000 → $3,421 (+70.5%)
  Max Drawdown: -12.3% ✓ (limit: <20%)
  Longest Losing Streak: 4 trades ✓ (limit: <6)

═══════════════════════════════════════════════════
FINAL VERDICT: ✅ SYSTEM PASSES VALIDATION
═══════════════════════════════════════════════════

Reports saved to reports/
```

**Acceptance Criteria:**
- [ ] Single `python main.py` command runs all phases
- [ ] Progress shown in console
- [ ] All intermediate data saved
- [ ] Final verdict clear (PASS/FAIL)

---

### Task 6.2: Create README & Documentation
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 45 min  
**Assigned To:** Developer  
**Dependency:** Task 6.1  

**File:** `README.md`

**Description:**
User-friendly guide to running the validator.

**README Should Include:**
1. **Quick Start**
   ```bash
   pip install -r requirements.txt
   python main.py
   ```

2. **What This System Does**
   - Brief overview of 4 phases
   - What gets validated

3. **Configuration**
   - How to adjust weights in `config/weights.json`
   - How to change asset list in `config/assets.json`

4. **Understanding Results**
   - What >60% win rate means
   - What Sharpe ratio >0.5 means
   - How to interpret equity curve

5. **Troubleshooting**
   - Binance API issues
   - Missing data for some assets
   - Calculation errors

6. **Next Steps**
   - If PASS: ready for paper trading
   - If FAIL: what to adjust

**Acceptance Criteria:**
- [ ] README complete and clear
- [ ] Instructions tested (they work)
- [ ] No jargon without explanation

---

## EPIC 7: TESTING & VALIDATION (2 hours)

### Task 7.1: Unit Testing
**Status:** 🟦 TODO  
**Story Points:** 2  
**Time Estimate:** 45 min  
**Assigned To:** QA / Developer  
**Dependency:** All code tasks  

**File:** `tests/test_*.py` (multiple files)

**Description:**
Write unit tests for each module.

**Tests to Write:**
```python
# tests/test_indicators.py
def test_ema_calculation():
    """EMA should be between min and max price."""
    pass

def test_rsi_range():
    """RSI should be between 0-100."""
    pass

def test_macd_histogram():
    """MACD histogram should match calculation."""
    pass

# tests/test_signal_score.py
def test_signal_score_range():
    """Score should be 0-100."""
    pass

def test_zone_classification():
    """Zone classification should match threshold."""
    pass

# tests/test_backtest.py
def test_pnl_calculation():
    """P&L should match entry/exit prices."""
    pass

def test_equity_curve():
    """Equity curve should be monotonic or reasonable."""
    pass
```

**Acceptance Criteria:**
- [ ] All modules have unit tests
- [ ] Tests pass locally
- [ ] Coverage >80% of code

**Run Tests:**
```bash
pytest tests/ -v
```

---

### Task 7.2: End-to-End Integration Test
**Status:** 🟦 TODO  
**Story Points:** 1  
**Time Estimate:** 30 min  
**Assigned To:** QA / Developer  
**Dependency:** Task 7.1  

**File:** `tests/test_integration.py`

**Description:**
Test full pipeline on small dataset.

**Test:**
```python
def test_full_pipeline():
    """Run all 4 phases on 1 asset, verify output."""
    # Download 3 months of data for BTCUSDT only
    # Run full backtest
    # Verify reports generated
    # Assert account balance > 0
    pass
```

**Acceptance Criteria:**
- [ ] Full pipeline runs without errors
- [ ] Output files generated
- [ ] No exceptions or crashes

---

## EPIC 8: DEPLOYMENT & HANDOFF (1 hour)

### Task 8.1: Package & Version
**Status:** 🟦 TODO  
**Story Points:** 1  
**Time Estimate:** 30 min  
**Assigned To:** Developer  

**Description:**
Finalize for distribution.

**Checklist:**
- [ ] `requirements.txt` complete and tested
- [ ] Version number in `__init__.py` or setup.py
- [ ] .gitignore created (ignore data/, reports/, .cache/)
- [ ] License added (MIT or Apache)

---

### Task 8.2: Final Documentation & Delivery
**Status:** 🟦 TODO  
**Story Points:** 1  
**Time Estimate:** 30 min  
**Assigned To:** Documentation Lead  

**Description:**
Prepare final hand-off.

**Deliverables:**
- [ ] README reviewed and complete
- [ ] Example output reports included
- [ ] Troubleshooting guide
- [ ] Video walkthrough (optional)
- [ ] Source code clean & commented

---

## Dependency Graph

```
1.1 (Project Setup)
 ├─ 1.2 (Config)
 │  ├─ 2.1 (Fetch Data)
 │  │  ├─ 2.2 (Validate)
 │  │  │  ├─ 3.1 (Indicators)
 │  │  │  │  ├─ 3.2 (Regime)
 │  │  │  │  │  ├─ 3.3 (Signal Score)
 │  │  │  │  │  │  ├─ 3.4 (Forward Returns)
 │  │  │  │  │  │  │  ├─ 3.5 (Export)
 │  │  │  │  │  │  │  │  ├─ 4.1 (Stats)
 │  │  │  │  │  │  │  │  │  ├─ 4.2 (Validation)
 │  │  │  │  │  │  │  │  │  │  ├─ 4.3 (Reports)
 │  │  │  │  │  │  │  │  │  │  │  ├─ 5.1 (Backtest Sim)
 │  │  │  │  │  │  │  │  │  │  │  │  ├─ 5.2 (Drawdown)
 │  │  │  │  │  │  │  │  │  │  │  │  │  ├─ 5.3 (Charts)
 │  │  │  │  │  │  │  │  │  │  │  │  │  │  ├─ 6.1 (Orchestration)
 │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  ├─ 6.2 (README)
 │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  ├─ 7.1 (Unit Tests)
 │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  ├─ 7.2 (Integration)
 │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  ├─ 8.1 (Package)
 │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  └─ 8.2 (Delivery)
```

---

## Prioritization & Timeline

**Priority Order (do in this sequence):**

| Week | Day | Tasks | Effort |
|------|-----|-------|--------|
| 1 | Mon | 1.1, 1.2 | 2 hrs |
| 1 | Tue | 2.1, 2.2 | 4 hrs |
| 1 | Wed | 3.1, 3.2, 3.3 | 5 hrs |
| 1 | Thu | 3.4, 3.5, 4.1, 4.2 | 5 hrs |
| 2 | Fri | 4.3, 5.1, 5.2, 5.3 | 6 hrs |
| 2 | Mon | 6.1, 6.2 | 2 hrs |
| 2 | Tue | 7.1, 7.2, 8.1, 8.2 | 3 hrs |

**Total: 27 hours over 2 weeks**

---

## Success Metrics

- ✅ All 4 phases run end-to-end without errors
- ✅ ENTER zone shows >60% win rate
- ✅ System consistent across 8+ assets
- ✅ Reports generated (HTML + CSV)
- ✅ Documentation complete
- ✅ Ready for paper trading or further iteration

