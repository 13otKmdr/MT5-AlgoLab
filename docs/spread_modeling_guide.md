# Spread Modeling Guide

Realistic spread cost modeling for backtesting with session-based widening and news event adjustments.

## Overview

Static spreads in backtesting create unrealistically favorable results. Real-world spread widening during news events and session transitions significantly impacts strategy profitability, especially for:

- **Scalpers** trading during volatile session opens
- **News traders** entering during high-impact announcements
- **Overnight traders** holding through low-liquidity periods

The spread modeling system provides:
- **Symbol-specific base spreads** matching live broker conditions
- **Session transition multipliers** for Asian/London/NY opens and overnight periods
- **News event widening** using economic calendar data
- **Comprehensive spread cost tracking** in backtest metrics
- **Cumulative multiplier application** with maximum caps to prevent unrealistic values

## Why Spread Modeling Matters

### Impact on Strategy Performance

Consider a EURUSD strategy with 1-pip ($0.0001) base spread:
- **London Open (2.0x multiplier)**: Spread widens to 2 pips
- **High-impact news (3.0x multiplier)**: Spread widens to 6 pips
- **Combined effect**: Up to 6 pips during news at session open

For a strategy with 15-pip average profit:
- **Static spread backtest**: 15 - 1 = 14 pips net profit
- **Realistic spread**: 15 - 6 = 9 pips net profit (36% reduction!)

### Who Should Use Spread Modeling

| Trader Type | Impact | Recommendation |
|-------------|--------|----------------|
| **NNFX trend followers** | Medium | Enable session multipliers |
| **Scalpers** | High | Enable all multipliers |
| **News traders** | Critical | Enable news multipliers |
| **Swing traders** | Low | Base spreads sufficient |
| **Position traders** | Minimal | Optional feature |

## Architecture

### Components

1. **SpreadCalculator** (`StrategyFactory/backtesting/spread_calculator.py`)
   - Core spread calculation engine
   - Session detection (Asian, London, NY, overnight)
   - News event integration via NewsCalendarLoader
   - Price adjustment methods for entry/exit

2. **SpreadConfigLoader** (`StrategyFactory/backtesting/spread_loader.py`)
   - Configuration file management
   - Hot-reload support for runtime updates
   - Symbol-specific spread lookup
   - Multiplier retrieval methods

3. **Spread Configuration** (`StrategyFactory/config/spread_config.json`)
   - Base spreads per symbol category
   - Session transition multipliers
   - News event multipliers
   - Default values and limits

4. **Position Enhancement** (`StrategyFactory/backtesting/position.py`)
   - Entry/exit spread cost tracking
   - Total spread cost aggregation
   - Per-trade spread breakdown

5. **Metrics Integration** (`StrategyFactory/backtesting/metrics.py`)
   - Spread cost aggregation across all trades
   - Average spread cost per trade
   - Entry vs exit spread breakdown

### Data Flow

```
Backtest Request
        ↓
SpreadCalculator.get_spread(symbol, timestamp)
        ↓
Detect Session → Apply Session Multiplier
        ↓
Check News → Apply News Multiplier
        ↓
Apply Maximum Cap → Return Final Spread
        ↓
Adjust Entry/Exit Prices
        ↓
Track Costs in Position
        ↓
Aggregate in PerformanceMetrics
```

## Configuration Guide

### Spread Configuration Structure

The `spread_config.json` file contains:

```json
{
  "description": "Spread configuration for backtesting...",
  "version": "1.0",
  "multipliers": {
    "session_transitions": {
      "asian_open": {
        "multiplier": 1.5,
        "description": "Spread multiplier during Asian session open",
        "duration_minutes": 120
      },
      "london_open": {
        "multiplier": 2.0,
        "description": "Spread multiplier during London session open",
        "duration_minutes": 120
      },
      "ny_open": {
        "multiplier": 1.8,
        "description": "Spread multiplier during New York session open",
        "duration_minutes": 120
      },
      "overnight": {
        "multiplier": 1.3,
        "description": "Spread multiplier during overnight low-liquidity periods",
        "duration_minutes": 240
      }
    },
    "news_events": {
      "high_impact": {
        "multiplier": 3.0,
        "description": "Spread multiplier during high-impact news events",
        "duration_minutes": 15
      },
      "medium_impact": {
        "multiplier": 2.0,
        "description": "Spread multiplier during medium-impact news events",
        "duration_minutes": 10
      }
    }
  },
  "symbols": {
    "forex_majors": {
      "EURUSD": {
        "base_spread": 0.0001,
        "description": "Euro / US Dollar",
        "typical_spread_pips": 1.0
      }
    },
    "commodities": {
      "XAUUSD": {
        "base_spread": 0.30,
        "description": "Gold",
        "typical_spread_pips": 30.0
      }
    }
  },
  "defaults": {
    "base_spread": 0.0001,
    "session_multiplier": 1.0,
    "news_multiplier": 1.0,
    "max_spread_multiplier": 5.0
  }
}
```

### Adding a New Symbol

Edit `StrategyFactory/config/spread_config.json`:

```json
{
  "symbols": {
    "forex_exotics": {
      "USDCZK": {
        "base_spread": 0.002,
        "description": "US Dollar / Czech Koruna",
        "typical_spread_pips": 20.0
      }
    }
  }
}
```

### Adjusting Multipliers

**For conservative modeling** (tight spreads):
```json
{
  "multipliers": {
    "session_transitions": {
      "london_open": {"multiplier": 1.5},
      "ny_open": {"multiplier": 1.3}
    },
    "news_events": {
      "high_impact": {"multiplier": 2.0}
    }
  }
}
```

**For aggressive modeling** (wide spreads):
```json
{
  "multipliers": {
    "session_transitions": {
      "london_open": {"multiplier": 3.0},
      "ny_open": {"multiplier": 2.5},
      "overnight": {"multiplier": 2.0}
    },
    "news_events": {
      "high_impact": {"multiplier": 5.0},
      "medium_impact": {"multiplier": 3.0}
    }
  }
}
```

### Session Transition Times (GMT)

| Session | Start Time (GMT) | Duration | Typical Multiplier |
|---------|------------------|----------|-------------------|
| **Asian Open** | 00:00 | 2 hours | 1.5x |
| **London Open** | 07:00 | 2 hours | 2.0x |
| **NY Open** | 12:00 | 2 hours | 1.8x |
| **Overnight** | 20:00 | 4 hours | 1.3x |

## Usage Examples

### Basic Spread Calculation

```python
from datetime import datetime
from StrategyFactory.backtesting.spread_calculator import SpreadCalculator

# Initialize with default configuration
calc = SpreadCalculator()

# Get spread for specific time
spread = calc.get_spread("EURUSD", datetime(2024, 1, 15, 8, 30))
print(f"Spread: {spread:.6f}")  # Output: Spread: 0.000200 (2 pips at London open)

# Get spread at normal time
spread = calc.get_spread("EURUSD", datetime(2024, 1, 15, 14, 0))
print(f"Spread: {spread:.6f}")  # Output: Spread: 0.000100 (1 pip base spread)
```

### Spread with News Events

```python
# Get spread during news event
spread = calc.get_spread(
    "EURUSD",
    datetime(2024, 1, 15, 14, 30),  # During US CPI release
    has_news=True,
    news_impact='high_impact'
)
print(f"Spread during news: {spread:.6f}")  # Output: Spread: 0.000300 (3 pips)

# Combined session + news multiplier
spread_london_news = calc.get_spread(
    "EURUSD",
    datetime(2024, 1, 15, 8, 30),  # London open + news
    has_news=True,
    news_impact='high_impact'
)
# Base: 0.0001 * Session: 2.0 * News: 3.0 = 0.000600 (6 pips, capped at 5.0x max)
print(f"Spread (London + News): {spread_london_news:.6f}")
```

### Adjusting Entry/Exit Prices

```python
# Adjust entry price for spread (long position)
entry_price = 1.0850
adjusted_entry, entry_spread = calc.adjust_entry_price(
    "EURUSD",
    entry_price,
    datetime(2024, 1, 15, 8, 30),
    direction='long'
)
print(f"Original: {entry_price:.5f}, Adjusted: {adjusted_entry:.5f}, Spread: {entry_spread:.5f}")
# Output: Original: 1.08500, Adjusted: 1.08520, Spread: 0.00020

# Adjust exit price for spread (long position)
exit_price = 1.0870
adjusted_exit, exit_spread = calc.adjust_exit_price(
    "EURUSD",
    exit_price,
    datetime(2024, 1, 15, 14, 0),
    direction='long'
)
print(f"Original: {exit_price:.5f}, Adjusted: {adjusted_exit:.5f}, Spread: {exit_spread:.5f}")
# Output: Original: 1.08700, Adjusted: 1.08690, Spread: 0.00010
```

### Session Detection

```python
# Detect current session
session = calc.detect_session(datetime(2024, 1, 15, 8, 0))
print(f"Session: {session}")  # Output: Session: london_open

session_info = calc.get_session_info(datetime(2024, 1, 15, 8, 0))
print(f"Session info: {session_info}")
# Output: {
#   'session': 'london_open',
#   'in_transition': True,
#   'multiplier': 2.0,
#   'duration_minutes': 120
# }

# Check if high-spread period
is_high_spread = calc.is_high_spread_period(datetime(2024, 1, 15, 8, 30))
print(f"High spread period: {is_high_spread}")  # Output: True
```

### Detailed Spread Breakdown

```python
# Get detailed breakdown of spread calculation
breakdown = calc.get_spread_breakdown(
    "EURUSD",
    datetime(2024, 1, 15, 8, 30),
    has_news=True,
    news_impact='high_impact'
)

print("Spread Breakdown:")
print(f"  Base Spread: {breakdown['base_spread']:.6f}")
print(f"  Session: {breakdown['session']}")
print(f"  Session Multiplier: {breakdown['session_multiplier']:.2f}x")
print(f"  Has News: {breakdown['has_news']}")
print(f"  News Impact: {breakdown['news_impact']}")
print(f"  News Multiplier: {breakdown['news_multiplier']:.2f}x")
print(f"  Total Multiplier: {breakdown['total_multiplier']:.2f}x")
print(f"  Final Spread: {breakdown['final_spread']:.6f}")
print(f"  Is Capped: {breakdown['is_capped']}")

# Output:
# Spread Breakdown:
#   Base Spread: 0.000100
#   Session: london_open
#   Session Multiplier: 2.00x
#   Has News: True
#   News Impact: high_impact
#   News Multiplier: 3.00x
#   Total Multiplier: 5.00x
#   Final Spread: 0.000500
#   Is Capped: True
```

### Integration with BacktestEngine

```python
from StrategyFactory.backtesting.engine import BacktestEngine
from StrategyFactory.backtesting.spread_calculator import SpreadCalculator
from StrategyFactory.strategies.dynamic_strategy import DynamicNNFXStrategy

# Initialize spread calculator
spread_calc = SpreadCalculator()

# Initialize strategy
strategy = DynamicNNFXStrategy(...)

# Initialize engine with spread configuration
engine = BacktestEngine(
    strategy=strategy,
    data=data,
    symbol="EURUSD",
    spread_config=spread_calc  # Pass spread calculator
)

# Run backtest - spread costs automatically applied
results = engine.run_backtest()

# Access spread metrics
print(f"Total Spread Cost: ${results['metrics']['total_spread_cost']:.2f}")
print(f"Avg Spread Cost per Trade: ${results['metrics']['avg_spread_cost']:.2f}")
print(f"Entry Spread Cost: ${results['metrics']['total_entry_spread_cost']:.2f}")
print(f"Exit Spread Cost: ${results['metrics']['total_exit_spread_cost']:.2f}")
```

### News Calendar Integration

```python
from StrategyFactory.backtesting.spread_calculator import SpreadCalculator
from DiscoveryEngine.bridge.news_calendar_loader import NewsCalendarLoader

# Initialize news calendar loader
news_loader = NewsCalendarLoader("data/news")

# Initialize spread calculator with news integration
calc = SpreadCalculator(
    news_loader=news_loader,
    news_hours_before=1,  # Check 1 hour before
    news_hours_after=1,   # Check 1 hour after
    news_impact_filter=['High', 'Medium']  # Only High/Medium impact
)

# Auto-detect news events
spread_auto = calc.get_spread("EURUSD", datetime(2024, 1, 15, 14, 30))
# NewsCalendarLoader automatically checks if there's news at this time
```

## Spread Metrics in Backtest Results

After running a backtest with spread modeling, the results include comprehensive spread cost metrics:

```python
{
  "total_trades": 150,
  "total_profit": 4500.00,

  # Spread Cost Metrics
  "total_entry_spread_cost": 45.00,    # Total spread paid on entries
  "total_exit_spread_cost": 30.00,     # Total spread paid on exits
  "total_spread_cost": 75.00,          # Combined spread costs
  "avg_entry_spread_cost": 0.30,       # Average entry spread per trade
  "avg_exit_spread_cost": 0.20,        # Average exit spread per trade
  "avg_spread_cost": 0.50              # Average total spread per trade
}
```

### Interpreting Spread Metrics

- **total_spread_cost / total_profit**: Should be < 5% for healthy strategies
- **avg_spread_cost**: Compare to avg_pips to understand spread impact
- **entry_spread_cost vs exit_spread_cost**: Identify which side is more costly

```python
# Example: Evaluate spread impact
profit_after_spread = results['metrics']['total_profit'] - results['metrics']['total_spread_cost']
spread_impact_pct = (results['metrics']['total_spread_cost'] / results['metrics']['total_profit']) * 100

print(f"Gross Profit: ${results['metrics']['total_profit']:.2f}")
print(f"Spread Costs: ${results['metrics']['total_spread_cost']:.2f}")
print(f"Net Profit: ${profit_after_spread:.2f}")
print(f"Spread Impact: {spread_impact_pct:.1f}%")

# Output:
# Gross Profit: $4500.00
# Spread Costs: $75.00
# Net Profit: $4425.00
# Spread Impact: 1.7%  ✅ Healthy (< 5%)
```

## Symbol Categories and Base Spreads

### Forex Majors (1-2 pips)

| Symbol | Base Spread | Typical Pips | Description |
|--------|-------------|--------------|-------------|
| EURUSD | 0.0001 | 1.0 | Euro / US Dollar |
| GBPUSD | 0.0001 | 1.0 | British Pound / US Dollar |
| USDJPY | 0.01 | 1.0 | US Dollar / Japanese Yen |
| USDCHF | 0.0001 | 1.5 | US Dollar / Swiss Franc |
| USDCAD | 0.0001 | 1.5 | US Dollar / Canadian Dollar |
| AUDUSD | 0.0001 | 1.0 | Australian Dollar / US Dollar |
| NZDUSD | 0.0001 | 1.5 | New Zealand Dollar / US Dollar |

### Forex Minors (2-4 pips)

| Symbol | Base Spread | Typical Pips | Description |
|--------|-------------|--------------|-------------|
| EURGBP | 0.0002 | 2.0 | Euro / British Pound |
| EURJPY | 0.02 | 2.0 | Euro / Japanese Yen |
| GBPJPY | 0.03 | 3.0 | British Pound / Japanese Yen |
| GBPAUD | 0.0003 | 3.5 | British Pound / Australian Dollar |
| AUDJPY | 0.02 | 2.5 | Australian Dollar / Japanese Yen |

### Commodities (Variable)

| Symbol | Base Spread | Typical Pips | Description |
|--------|-------------|--------------|-------------|
| XAUUSD | 0.30 | 30.0 | Gold (wider spread) |
| XAGUSD | 0.03 | 30.0 | Silver |
| USOIL | 0.03 | 3.0 | US Crude Oil |
| UKOIL | 0.04 | 4.0 | UK Brent Oil |

### Indices (Variable)

| Symbol | Base Spread | Typical Pips | Description |
|--------|-------------|--------------|-------------|
| US500 | 0.5 | 5.0 | S&P 500 |
| US100 | 1.0 | 10.0 | Nasdaq 100 |
| US30 | 2.5 | 25.0 | Dow Jones |
| GER40 | 1.5 | 15.0 | Germany DAX 40 |

## Best Practices

### 1. Match Spreads to Your Broker

Use spread values that match your live broker conditions:

```python
# Check current broker spreads in MT5
# → Right-click symbol → Specification
# → Update base_spread in spread_config.json
```

### 2. Use Session Multipliers for Intraday Strategies

```python
# Enable session multipliers for intraday strategies
calc = SpreadCalculator()  # Default: multipliers enabled

# Disable for swing/position strategies
calc = SpreadCalculator(config_path={'session_multiplier': 1.0})
```

### 3. Test Spread Impact

Always run backtests with and without spread modeling:

```python
# Without spread (baseline)
engine_no_spread = BacktestEngine(strategy, data, symbol="EURUSD")
results_no_spread = engine_no_spread.run_backtest()

# With spread (realistic)
engine_with_spread = BacktestEngine(
    strategy, data, symbol="EURUSD",
    spread_config=SpreadCalculator()
)
results_with_spread = engine_with_spread.run_backtest()

# Compare
performance_degradation = (
    (results_no_spread['total_profit'] - results_with_spread['total_profit']) /
    results_no_spread['total_profit']
) * 100

print(f"Spread Impact: {performance_degradation:.1f}%")
# If > 10%, spread costs are significantly hurting performance
```

### 4. Monitor Spread Cost Percentage

```python
spread_cost_ratio = results['metrics']['total_spread_cost'] / results['metrics']['total_profit']

if spread_cost_ratio > 0.05:  # > 5%
    print("⚠️  Warning: Spread costs are high")
    print("   Consider:")
    print("   - Trading during lower-spread periods")
    print("   - Avoiding session opens")
    print("   - Using wider stop losses")
    print("   - Switching to lower-spread broker")
```

### 5. Adjust for Different Timeframes

Higher timeframes (D1, W1) are less affected by spread:

```python
# For H1/H4: Full spread modeling
calc = SpreadCalculator()

# For D1+: Reduced multipliers (spreads less significant)
calc = SpreadCalculator(config_path={
    'session_multiplier': 1.2,  # Reduced from 2.0
    'news_multiplier': 1.5      # Reduced from 3.0
})
```

### 6. Validate Against Live Results

Compare backtest spread costs to live trading:

```python
# After 1 month of live trading:
# 1. Calculate actual spread costs from trade history
# 2. Compare to backtest spread metrics
# 3. Adjust multipliers if discrepancy > 20%

live_avg_spread = 0.45  # From MT5 trade history
backtest_avg_spread = results['metrics']['avg_spread_cost']

if abs(live_avg_spread - backtest_avg_spread) / backtest_avg_spread > 0.2:
    print("⚠️  Spread mismatch > 20% - recalibrate spread_config.json")
```

## Troubleshooting

### Common Issues

**Issue**: Spread costs seem too high
```
Backtest shows $500 spread cost on $1000 profit (50%)
```

**Possible Causes**:
1. Multipliers too aggressive (check spread_config.json)
2. Trading during high-spread periods (session opens, news)
3. Small profit targets (< 10 pips) make spread impact large

**Solutions**:
```python
# Reduce multipliers
calc = SpreadCalculator(config_path={
    'session_multiplier': 1.3,  # From 2.0
    'news_multiplier': 2.0      # From 3.0
})

# Or avoid high-spread periods
# → Add session filter to strategy
# → Add news filter to strategy
```

**Issue**: Spread costs not appearing in results
```
total_spread_cost: 0.0 in backtest metrics
```

**Possible Causes**:
1. Spread calculator not initialized in BacktestEngine
2. Position objects not tracking spread costs
3. Metrics not aggregating spread costs

**Solutions**:
```python
# Verify spread calculator is passed to engine
engine = BacktestEngine(
    strategy=strategy,
    data=data,
    symbol="EURUSD",
    spread_config=SpreadCalculator()  # Must be provided
)

# Verify Position tracks spread
from StrategyFactory.backtesting.position import Position
pos = Position(0, 1.0850, 1.0800, 1.0900, 0.01, entry_spread=0.0002)
assert hasattr(pos, 'entry_spread')
assert hasattr(pos, 'total_spread_cost')
```

**Issue**: News spread widening not working
```
Spreads not widening during news events
```

**Possible Causes**:
1. NewsCalendarLoader not initialized
2. News data file missing or incorrect format
3. Timezone mismatch (news times in local, not GMT)

**Solutions**:
```python
# Verify news loader initialization
from DiscoveryEngine.bridge.news_calendar_loader import NewsCalendarLoader

news_loader = NewsCalendarLoader("data/news")
calc = SpreadCalculator(news_loader=news_loader)

# Verify news data exists
import os
assert os.path.exists("data/news/USD_2024.csv")

# Check news times are in GMT (not local time)
# → Convert if necessary
```

**Issue**: Session detection incorrect
```
London open detected at wrong time
```

**Possible Causes**:
1. Timestamps not in GMT timezone
2. System timezone affecting time calculations

**Solutions**:
```python
# Ensure all timestamps are timezone-naive (GMT)
from datetime import datetime
import pandas as pd

# Convert timezone-aware to naive
timestamp = pd.Timestamp('2024-01-15 08:00:00+00:00')
if timestamp.tz is not None:
    timestamp = timestamp.tz_localize(None)

# Now use in spread calculation
spread = calc.get_spread("EURUSD", timestamp)
```

### Debug Commands

```python
# Test spread calculation
python -c "
from datetime import datetime
from StrategyFactory.backtesting.spread_calculator import SpreadCalculator
calc = SpreadCalculator()
print('EURUSD spread at London open:', calc.get_spread('EURUSD', datetime(2024, 1, 15, 8, 0)))
print('EURUSD spread normal:', calc.get_spread('EURUSD', datetime(2024, 1, 15, 14, 0)))
"

# Test session detection
python -c "
from datetime import datetime
from StrategyFactory.backtesting.spread_calculator import SpreadCalculator
calc = SpreadCalculator()
print('Session at 08:00 GMT:', calc.detect_session(datetime(2024, 1, 15, 8, 0)))
print('Session at 14:00 GMT:', calc.detect_session(datetime(2024, 1, 15, 14, 0)))
"

# Validate configuration
python -c "
import json
with open('StrategyFactory/config/spread_config.json') as f:
    config = json.load(f)
    print('EURUSD base spread:', config['symbols']['forex_majors']['EURUSD']['base_spread'])
    print('London multiplier:', config['multipliers']['session_transitions']['london_open']['multiplier'])
"
```

### Unit Tests

```bash
# Run spread calculator tests
pytest tests/test_spread_calculator.py -v

# Run spread integration tests
pytest tests/test_spread_integration.py -v

# Run all backtesting tests
pytest tests/test_backtesting_engine.py tests/test_position_management.py -v
```

## Advanced Configuration

### Custom Multiplier Strategies

```python
# Aggressive scalping configuration (wide spreads)
scalping_config = {
    'session_multiplier': 3.0,
    'news_multiplier': 5.0,
    'max_spread_multiplier': 10.0
}

# Swing trading configuration (minimal spread impact)
swing_config = {
    'session_multiplier': 1.2,
    'news_multiplier': 1.5,
    'max_spread_multiplier': 3.0
}

# News trading configuration (focus on news widening)
news_config = {
    'session_multiplier': 1.0,
    'news_multiplier': 4.0,
    'max_spread_multiplier': 6.0
}
```

### Dynamic Multiplier Adjustment

```python
class AdaptiveSpreadCalculator(SpreadCalculator):
    """Adjust multipliers based on volatility"""

    def get_spread(self, symbol, timestamp, volatility=None):
        base_spread = super().get_spread(symbol, timestamp)

        # Increase spread during high volatility
        if volatility and volatility > 0.02:  # 2% daily volatility
            return base_spread * 1.5

        return base_spread
```

### Broker-Specific Configurations

```python
# ECN broker (tighter spreads, commission-based)
ecn_config = {
    'EURUSD': {'base_spread': 0.00005}  # 0.5 pips + commission
}

# Retail broker (wider spreads, no commission)
retail_config = {
    'EURUSD': {'base_spread': 0.0001}  # 1 pip, no commission
}
```

## References

- **SpreadCalculator**: `StrategyFactory/backtesting/spread_calculator.py`
- **SpreadConfigLoader**: `StrategyFactory/backtesting/spread_loader.py`
- **Spread Configuration**: `StrategyFactory/config/spread_config.json`
- **Position Tracking**: `StrategyFactory/backtesting/position.py`
- **Metrics Calculation**: `StrategyFactory/backtesting/metrics.py`
- **Backtest Engine**: `StrategyFactory/backtesting/engine.py`
- **Unit Tests**: `tests/test_spread_calculator.py`, `tests/test_spread_integration.py`
- **Related Feature**: News Calendar Integration (`docs/NEWS_CALENDAR_INTEGRATION.md`)

## Version History

### v1.0 (2024-02-02)
- Initial release of spread modeling system
- Session transition detection
- News event spread widening
- Comprehensive spread cost tracking
- Hot-reload configuration support
