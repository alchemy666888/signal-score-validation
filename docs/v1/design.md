# SIGNAL SCORE VALIDATION SYSTEM — Design

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    SIGNAL VALIDATOR PIPELINE                     │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Phase 1: DATA COLLECTION                                 │   │
│  ├──────────────────────────────────────────────────────────┤   │
│  │ • Fetch historical 4H candles (Binance Public API)       │   │
│  │ • Validate data completeness (no gaps)                   │   │
│  │ • Store as CSV (raw_data/)                               │   │
│  └──────────────────────────────────────────────────────────┘   │
│                              ↓                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Phase 2: SIGNAL CALCULATION                              │   │
│  ├──────────────────────────────────────────────────────────┤   │
│  │ • Calculate technical indicators (EMA, RSI, MACD, etc)   │   │
│  │ • Detect regime (TRENDING, RANGING, VOLATILE)            │   │
│  │ • Compute signal score (0-100) for each candle           │   │
│  │ • Calculate forward-looking returns                       │   │
│  │ • Export enriched dataset as CSV (processed_data/)        │   │
│  └──────────────────────────────────────────────────────────┘   │
│                              ↓                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Phase 3: STATISTICAL ANALYSIS                            │   │
│  ├──────────────────────────────────────────────────────────┤   │
│  │ • Win rate by zone (ENTER, PREPARE, NO_TRADE)            │   │
│  │ • Profit factor & Sharpe ratio                           │   │
│  │ • Consistency checks (by asset, by month)                │   │
│  │ • Generate HTML report + CSV summary                     │   │
│  │ • Store in reports/                                       │   │
│  └──────────────────────────────────────────────────────────┘   │
│                              ↓                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Phase 4: DRAWDOWN ANALYSIS                               │   │
│  ├──────────────────────────────────────────────────────────┤   │
│  │ • Simulate trading account ($2k start)                   │   │
│  │ • Track P&L & drawdowns                                  │   │
│  │ • Calculate max drawdown, winning streak                 │   │
│  │ • Generate equity curve chart                            │   │
│  │ • Export trade log (backtest_trades.csv)                 │   │
│  └──────────────────────────────────────────────────────────┘   │
│                              ↓                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ OUTPUTS                                                   │   │
│  ├──────────────────────────────────────────────────────────┤   │
│  │ ✓ backtest_summary.html  (visual report)                 │   │
│  │ ✓ statistics.csv         (key metrics table)              │   │
│  │ ✓ backtest_trades.csv    (all trades logged)             │   │
│  │ ✓ validation_report.txt  (pass/fail checklist)           │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Module Structure

```
signal_validator/
├── main.py                 # Orchestrate all 4 phases
├── config.py              # Load config, defaults, parameters
├── config/
│   ├── weights.json       # Signal score component weights (adjustable)
│   └── assets.json        # List of 12 assets to backtest
│
├── src/
│   ├── __init__.py
│   ├── fetch_data.py      # Phase 1: Binance API + data validation
│   ├── indicators.py      # Phase 2: Technical indicator calculations
│   ├── signal_score.py    # Phase 2: Signal scoring logic
│   ├── regime_detector.py # Phase 2: Regime classification
│   ├── backtest.py        # Phase 3 & 4: Analysis + simulation
│   └── reporter.py        # Generate HTML/CSV reports
│
├── data/
│   ├── raw/               # Raw OHLCV CSVs from Binance
│   ├── processed/         # Enriched data with indicators + scores
│   └── cache/             # Downloaded candles (avoid re-fetch)
│
├── reports/               # Generated HTML/CSV outputs
│   ├── backtest_summary.html
│   ├── statistics.csv
│   ├── backtest_trades.csv
│   └── validation_report.txt
│
└── README.md              # Usage instructions
```

---

## Data Models

### 1. Raw Candle Data (Phase 1 Output)

**File:** `data/raw/{asset}_4h.csv`

```csv
timestamp,open,high,low,close,volume
2025-06-20 00:00:00,63000,64000,62900,63884,1437.35
2025-06-20 04:00:00,63884,64100,63700,63950,1520.10
...
```

**Schema:**
- `timestamp`: ISO format (YYYY-MM-DD HH:MM:SS)
- `open`, `high`, `low`, `close`: Float (asset price)
- `volume`: Float (asset volume traded)

---

### 2. Enriched Data with Indicators & Scores (Phase 2 Output)

**File:** `data/processed/{asset}_4h_enriched.csv`

```csv
timestamp,asset,close,ema20,ema50,rsi14,macd,macd_signal,macd_hist,atr14,adx14,bb_upper,bb_middle,bb_lower,volume,volume_sma20,regime,trend_component,momentum_component,volatility_component,volume_component,regime_component,signal_score,zone,next_4h_return,next_24h_return
2025-06-20 00:00:00,BTCUSDT,63884,63769.70,64116.52,49.87,−263.68,−387.66,123.97,766.31,14.33,65211.76,63586.20,61960.64,1437.35,5910.17,RANGING,15,17,10,5,10,57,PREPARE,0.001034,0.001847
...
```

**Key Columns:**
- Technical indicators: `ema20`, `ema50`, `rsi14`, `macd_hist`, `atr14`, `adx14`, etc.
- Signal components: `trend_component` (0-30), `momentum_component` (0-25), etc.
- **Signal score**: composite 0-100
- **Zone**: "ENTER" | "PREPARE" | "NO_TRADE"
- **Forward returns**: `next_4h_return`, `next_24h_return` (decimal, e.g., 0.001034 = +0.1034%)

---

### 3. Statistical Summary (Phase 3 Output)

**File:** `reports/statistics.csv`

```csv
metric,enter_zone,prepare_zone,no_trade_zone,overall
total_signals,342,521,614,1477
profitable_signals,228,298,312,838
win_rate,0.667,0.572,0.508,0.567
avg_win_pct,0.018,0.009,0.005,0.010
avg_loss_pct,-0.009,-0.007,-0.006,-0.007
profit_factor,1.560,1.203,0.903,1.231
sharpe_ratio,0.842,0.456,0.123,0.431
```

---

### 4. Backtest Trade Log (Phase 4 Output)

**File:** `reports/backtest_trades.csv`

```csv
trade_id,entry_date,asset,signal_score,zone,entry_price,exit_date,exit_price,holding_hours,pnl_dollars,pnl_pct,cumulative_balance
1,2025-06-20,BTCUSDT,75,ENTER,63884,2025-06-21,64200,24,12.60,0.005,2012.60
2,2025-06-21,NVDA,68,ENTER,208.75,2025-06-22,210.40,24,3.29,0.008,2015.89
3,2025-06-22,MU,55,PREPARE,1133.20,2025-06-23,1120.40,24,-6.41,-0.006,2009.48
...
```

---

### Configuration File (Adjustable)

**File:** `config/weights.json`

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
  },
  "assets": [
    "BTCUSDT", "ETHUSDT", "HYPEUSDT", "ZECUSDT",
    "XAUUSD", "CLUSD", "EURUSD",
    "NVDAUSDT", "MUUSDT", "SPCXUSDT", "SNDKUSDT", "INTCUSDT", "MRVLUSDT"
  ]
}
```

---

## Signal Score Calculation Logic

### Component 1: Trend (0-30 points)

```python
def trend_component(price, ema20, ema50):
    if price > ema20 > ema50:
        return 30  # Uptrend aligned
    elif price < ema20 < ema50:
        return 30  # Downtrend aligned
    elif ema20 > ema50:
        return 15  # Uptrend, but price not aligned
    else:
        return 0   # No trend or flat
```

### Component 2: Momentum (0-25 points)

```python
def momentum_component(rsi, macd_hist):
    rsi_score = 0
    if 40 <= rsi <= 70:        # Long bias: RSI in healthy range
        rsi_score = 25
    elif 30 <= rsi < 40:       # Approaching oversold
        rsi_score = 5
    elif 70 < rsi <= 80:       # Approaching overbought
        rsi_score = 5
    else:                       # Extreme (RSI <30 or >80)
        rsi_score = 0
    
    macd_score = 5 if macd_hist > 0 else 0  # Positive histogram = momentum
    return min(rsi_score + macd_score, 25)
```

### Component 3: Volatility (0-20 points)

```python
def volatility_component(adx):
    if adx > 30:
        return 20   # Strong trend = high volatility, tradeable
    elif 20 < adx <= 30:
        return 15   # Moderate trend
    elif adx <= 20:
        return 10   # Low volatility = ranging, grid-friendly
    else:
        return 0
```

### Component 4: Volume (0-15 points)

```python
def volume_component(volume, volume_sma20):
    if volume > volume_sma20 * 2:  # Volume spike
        return 15
    elif volume > volume_sma20:    # Above average
        return 15
    else:                          # Below average
        return 5
```

### Component 5: Regime Fit (0-10 points)

```python
def regime_component(regime, signal_type):
    # If trading strategy matches regime, give points
    if regime == "TRENDING" and signal_type == "MOMENTUM":
        return 10
    elif regime == "RANGING" and signal_type == "GRID":
        return 10
    elif regime == "VOLATILE" and signal_type == "MEAN_REVERSION":
        return 10
    else:
        return 0  # Strategy doesn't fit regime
```

### Total Signal Score

```python
def calculate_signal_score(trend, momentum, volatility, volume, regime_fit):
    # Ensure each component is within bounds
    trend = min(max(trend, 0), 30)
    momentum = min(max(momentum, 0), 25)
    volatility = min(max(volatility, 0), 20)
    volume = min(max(volume, 0), 15)
    regime_fit = min(max(regime_fit, 0), 10)
    
    total = trend + momentum + volatility + volume + regime_fit
    return min(total, 100)  # Cap at 100
```

---

## Technical Indicator Definitions

### EMA (Exponential Moving Average)

```python
# EMA20 = EMA with 20-period lookback
# EMA50 = EMA with 50-period lookback
# Uses pandas.Series.ewm(span=20).mean()
```

### RSI (Relative Strength Index)

```python
# RSI14 = (100 - (100 / (1 + RS)))
# RS = average gain / average loss over 14 periods
# Range: 0-100
# Interpretation:
#   RSI < 30: Oversold (potential reversal up)
#   30 < RSI < 70: Normal range
#   RSI > 70: Overbought (potential reversal down)
```

### MACD (Moving Average Convergence Divergence)

```python
# MACD line = EMA12 - EMA26
# Signal line = EMA9 of MACD line
# Histogram = MACD line - Signal line
# Interpretation:
#   Histogram > 0: Bullish momentum
#   Histogram < 0: Bearish momentum
#   Histogram increasing: Momentum strengthening
#   Histogram decreasing: Momentum weakening
```

### ADX (Average Directional Index)

```python
# ADX = 14-period Average of DX values
# DX = (|+DI - -DI|) / (|+DI + -DI|)
# Range: 0-100
# Interpretation:
#   ADX < 20: Weak or no trend (ranging)
#   20 < ADX < 30: Developing trend
#   ADX > 30: Strong trend
```

### Bollinger Bands

```python
# Middle Band = SMA20
# Upper Band = SMA20 + (2 × StdDev)
# Lower Band = SMA20 - (2 × StdDev)
# Width = (Upper - Lower) / Middle
# Interpretation:
#   Price near upper band: Overbought potential
#   Price near lower band: Oversold potential
#   Band width compressed: Low volatility
#   Band width expanded: High volatility
```

### ATR (Average True Range)

```python
# ATR14 = 14-period average of True Range
# True Range = max(H-L, |H-Close_prev|, |L-Close_prev|)
# Usage: Stop loss distance, volatility measure
```

---

## Regime Detection Logic

```python
def detect_regime(price, ema20, ema50, adx, bb_width):
    # TRENDING_UP
    if price > ema20 > ema50 and adx > 30:
        return "TRENDING_UP"
    
    # TRENDING_DOWN
    elif price < ema20 < ema50 and adx > 30:
        return "TRENDING_DOWN"
    
    # RANGING
    elif adx < 25 and bb_width < 0.10:  # Low volatility
        return "RANGING"
    
    # VOLATILE
    elif adx < 30 and bb_width > 0.15:  # High volatility
        return "VOLATILE"
    
    # MIXED/INDECISIVE
    else:
        return "MIXED"
```

---

## Backtesting Simulation Logic

### Account Tracking

```python
class BacktestAccount:
    def __init__(self, starting_capital=2000):
        self.balance = starting_capital
        self.trades = []
        self.peak_balance = starting_capital
        self.peak_date = None
        self.drawdowns = []
    
    def enter_trade(self, date, asset, signal_score, entry_price):
        position = {
            'entry_date': date,
            'asset': asset,
            'signal_score': signal_score,
            'entry_price': entry_price,
            'risk': 50  # Always $50 per trade
        }
        self.trades.append(position)
    
    def exit_trade(self, trade_idx, exit_date, exit_price):
        trade = self.trades[trade_idx]
        pnl = (exit_price - trade['entry_price']) / trade['entry_price'] * trade['risk']
        self.balance += pnl
        trade['pnl'] = pnl
        trade['exit_date'] = exit_date
        
        # Track peak balance for drawdown
        if self.balance > self.peak_balance:
            self.peak_balance = self.balance
            self.peak_date = exit_date
        
        # Track drawdown
        dd = (self.peak_balance - self.balance) / self.peak_balance
        self.drawdowns.append(dd)
```

### Entry/Exit Rules

1. **Only trade ENTER & PREPARE zones** (avoid NO_TRADE)
2. **Risk per trade**: $50 fixed
3. **Exit at next 4H candle** (hold 4 hours)
4. **No multiple positions** for same asset (sequential only)

---

## Data Flow Diagram

```
┌─────────────────────────┐
│ Binance Public API      │  (HTTPS)
│ /klines endpoint        │
└────────────┬────────────┘
             │ Fetch 4H candles
             ↓
┌─────────────────────────┐
│ validate_data()         │  Check for gaps, nulls
│ cache locally           │  Store in data/raw/
└────────────┬────────────┘
             │
             ↓
┌─────────────────────────┐
│ calculate_indicators()  │  EMA, RSI, MACD, ADX, BB, ATR
│ detect_regime()         │  TRENDING/RANGING/VOLATILE
└────────────┬────────────┘
             │
             ↓
┌─────────────────────────┐
│ calculate_signal_score()│  5 components → 0-100
│ classify_zone()         │  ENTER/PREPARE/NO_TRADE
└────────────┬────────────┘
             │
             ↓
┌─────────────────────────┐
│ calculate_forward_returns() │  Next 4H, next 24H
│ export_enriched_csv()   │
└────────────┬────────────┘
             │
             ↓
┌─────────────────────────┐
│ analyze_statistics()    │  Win rate, Sharpe, PF
│ backtest_simulation()   │  Drawdown, equity curve
└────────────┬────────────┘
             │
             ↓
┌─────────────────────────┐
│ generate_html_report()  │  Visual summary
│ export_csv_summary()    │  Metric tables
└─────────────────────────┘
```

---

## Error Handling & Edge Cases

### Data Issues
- **Missing candles:** Skip asset for that period, log warning
- **Invalid prices (NaN/Inf):** Drop row, interpolate if <5% of data
- **Duplicate timestamps:** Keep last, log warning
- **Binance API rate limit:** Retry with exponential backoff (3s → 6s → 12s)

### Calculation Issues
- **Insufficient history for indicators:** Skip first 50 candles (EMA20 needs 20+ lookback)
- **Division by zero in ATR/Bollinger:** Use previous valid value or default to 0
- **RSI at extremes:** Treat RSI > 80 as overbought (score 0), RSI < 20 as oversold (score 0)

### Backtest Issues
- **No forward return data:** Drop last 6 candles (no next 24H data available)
- **Account balance < 0:** Stop backtest, flag as catastrophic loss
- **Consecutive losses > 10:** Print warning, continue simulation

---

## Testing Strategy

### Unit Tests
- Test each signal component calculation
- Test regime detection on known patterns
- Test forward return calculation

### Integration Tests
- End-to-end backtest on 1 asset
- Verify statistics match manual calculation
- Verify CSV/HTML generation

### Validation Tests
- ENTER zone must have >55% win rate
- NO_TRADE zone must be near 50%
- Results must be consistent across ≥8 assets

