# Slippage Modeling

This module provides realistic slippage simulation for backtesting, accounting for the difference between expected execution price and actual fill price. Slippage modeling is critical for producing realistic backtest results that better reflect live trading conditions.

## Directory Structure

```
StrategyFactory/backtesting/
├── slippage_models.py              # Slippage model implementations
├── engine.py                       # Backtest engine with slippage integration
└── position.py                     # Position management (slippage applied at entry/exit)

StrategyFactory/config/
├── slippage_config.json            # Default slippage configurations
└── exit_options.json               # Exit optimization with slippage settings

StrategyFactory/strategies/
├── base_strategy.py                # Base strategy with slippage config support
└── dynamic_strategy.py             # Dynamic strategy with slippage integration

tests/
├── unit/test_slippage_models.py    # Unit tests for slippage models
└── integration/test_slippage_backtest.py  # Integration tests with backtest engine
```

## Overview

### What is Slippage?

Slippage is the difference between the expected price of a trade and the price at which the trade is actually executed. In forex trading, slippage occurs due to:

- **Market volatility** - Fast-moving markets with rapid price changes
- **Low liquidity** - Insufficient volume at requested price level
- **Broker execution** - Order routing and execution delays
- **Trading sessions** - Different liquidity conditions across sessions

### Why Model Slippage?

Backtests without slippage modeling produce **overly optimistic** results that don't translate to live trading. By modeling slippage:

- **More realistic results** - Accounts for execution costs
- **Better strategy evaluation** - Distinguishes robust strategies from fragile ones
- **Improved expectations** - Sets realistic performance targets
- **Risk management** - Accounts for execution uncertainty

## Slippage Models

The system provides three slippage models, each suited for different scenarios:

### 1. Fixed Slippage Model

**Description:** Applies a constant pip amount to all trades regardless of market conditions.

**Best For:**
- Initial backtesting and strategy validation
- Comparison scenarios (with vs without slippage)
- Simulating consistent broker markups
- Conservative estimation models

**Parameters:**
```python
{
    "model": "fixed",
    "fixed_pips": 0.5  # Constant slippage in pips
}
```

**Example Calculation:**
- Entry signal: EURUSD @ 1.10000
- Fixed slippage: 0.5 pips = 0.00005
- Long fill: 1.10005 (worse entry)
- Short fill: 1.09995 (worse entry)

**Typical Values:**
- Major pairs (EURUSD, GBPUSD): 0.3 - 1.0 pips
- Minor pairs: 0.5 - 2.0 pips
- Exotic pairs: 1.0 - 5.0 pips

### 2. Volatility Slippage Model

**Description:** Slippage scales with ATR (Average True Range). Higher volatility = more slippage.

**Best For:**
- Most realistic simulation
- Accounts for varying market conditions
- Strategies trading during different volatility regimes
- Production-quality backtests

**Parameters:**
```python
{
    "model": "volatility",
    "atr_multiplier": 0.1  # ATR multiplier for slippage calculation
}
```

**Example Calculation:**
- Current ATR: 0.0010 (10 pips)
- ATR multiplier: 0.1
- Slippage: 0.0010 × 0.1 = 0.0001 (1 pip)
- During news: ATR = 0.0030 → Slippage = 0.0003 (3 pips)
- During quiet: ATR = 0.0005 → Slippage = 0.00005 (0.5 pips)

**Typical Values:**
- Conservative: 0.05 - 0.10
- Moderate: 0.10 - 0.15
- Aggressive: 0.15 - 0.25

**Requirements:**
- ATR data must be available in backtest dataset
- ATR period typically 14 (configurable in strategy)

### 3. Session Slippage Model

**Description:** Time-based slippage that varies by trading session. Accounts for liquidity variations across trading hours.

**Best For:**
- Intraday strategies with session-specific behavior
- Strategies that trade during specific sessions
- Accounting for liquidity variations
- Strategies targeting session overlaps

**Parameters:**
```python
{
    "model": "session",
    "asian_pips": 0.2,      # Asian session (00:00-08:00 UTC)
    "london_pips": 0.5,    # London session (08:00-16:00 UTC)
    "ny_pips": 0.7,        # New York session (13:00-21:00 UTC)
    "overlap_pips": 1.0    # London-NY overlap (13:00-16:00 UTC)
}
```

**Trading Sessions (UTC):**
```
Asian Session:    00:00 - 08:00  (Lower volatility, lower slippage)
London Session:   08:00 - 16:00  (Moderate volatility)
NY Session:       13:00 - 21:00  (Higher volatility)
Overlap:          13:00 - 16:00  (Highest volatility and slippage)
Off-Hours:        21:00 - 00:00  (Uses asian_pips as default)
```

**Typical Values:**
- Asian: 0.1 - 0.3 pips
- London: 0.3 - 0.8 pips
- NY: 0.5 - 1.2 pips
- Overlap: 0.7 - 2.0 pips

**Requirements:**
- Timestamp data must be available in backtest dataset
- Timezone should be UTC or converted to UTC

## Usage in Strategy Factory

### Basic Slippage Configuration

```python
from StrategyFactory.strategies.dynamic_strategy import DynamicNNFXStrategy
from StrategyFactory.backtesting.slippage_models import create_slippage_model
from StrategyFactory.backtesting.engine import BacktestEngine

# Step 1: Configure strategy with slippage
strategy_config = {
    'trigger': {'name': 'TRIX', 'params': [14]},
    'confirmation': {'name': 'Aroon', 'params': [20]},
    'baseline': {'name': 'EMA', 'params': [200]},
    'volume': {'name': 'VolumeOscillator', 'params': [5, 10]},
    'exit': {'name': 'TRIX', 'params': [14]},
    'atr_period': 14,
    'atr_multiplier': 1.5,
    'max_hold': 50,

    # Slippage configuration
    'slippage': {
        'enabled': True,
        'model': 'fixed',  # or 'volatility' or 'session'
        'params': {
            'fixed_pips': 0.5  # Model-specific parameters
        }
    }
}

# Step 2: Initialize strategy (slippage config loaded automatically)
strategy = DynamicNNFXStrategy(strategy_config)

# Step 3: Create slippage model if enabled
slippage_config = strategy.get_slippage_config()
slippage_model = None
if slippage_config.get('enabled', False):
    slippage_model = create_slippage_model(slippage_config)
    print(f"Slippage model: {type(slippage_model).__name__}")
else:
    print("Slippage disabled")

# Step 4: Initialize BacktestEngine with slippage model
engine = BacktestEngine(
    strategy=strategy,
    initial_balance=10000,
    slippage_model=slippage_model  # Pass slippage model here
)

# Step 5: Run backtest - slippage applied at entry and exit
results = engine.run_backtest(
    symbol="EURUSD",
    timeframe="H1",
    start_date=datetime(2024, 1, 1),
    end_date=datetime(2024, 12, 31)
)

print(f"Trades: {len(results['trades'])}")
print(f"Win rate: {results['win_rate']:.2%}")
print(f"Total return: {results['total_return']:.2%}")
```

### Fixed Slippage Example

```python
# Conservative fixed slippage for major pairs
config = {
    'slippage': {
        'enabled': True,
        'model': 'fixed',
        'params': {
            'fixed_pips': 0.5  # 0.5 pips on all trades
        }
    }
}

strategy = DynamicNNFXStrategy(config)
slippage_model = create_slippage_model(strategy.get_slippage_config())

engine = BacktestEngine(strategy=strategy, slippage_model=slippage_model)
results = engine.run_backtest(...)
```

### Volatility-Based Slippage Example

```python
# Realistic slippage that scales with market conditions
config = {
    'slippage': {
        'enabled': True,
        'model': 'volatility',
        'params': {
            'atr_multiplier': 0.1  # 10% of ATR as slippage
        }
    }
}

strategy = DynamicNNFXStrategy(config)
slippage_model = create_slippage_model(strategy.get_slippage_config())

engine = BacktestEngine(strategy=strategy, slippage_model=slippage_model)
results = engine.run_backtest(...)
```

**Important:** Ensure ATR data is available:
```python
# Strategy config must include ATR period
config['atr_period'] = 14  # Required for volatility model
```

### Session-Based Slippage Example

```python
# Time-based slippage for intraday strategies
config = {
    'slippage': {
        'enabled': True,
        'model': 'session',
        'params': {
            'asian_pips': 0.2,      # Lower slippage during Asian session
            'london_pips': 0.5,    # Moderate during London
            'ny_pips': 0.7,        # Higher during NY
            'overlap_pips': 1.0    # Highest during overlap
        }
    }
}

strategy = DynamicNNFXStrategy(config)
slippage_model = create_slippage_model(strategy.get_slippage_config())

engine = BacktestEngine(strategy=strategy, slippage_model=slippage_model)
results = engine.run_backtest(...)
```

### Comparing With/Without Slippage

```python
# Run backtest WITHOUT slippage (baseline)
config_no_slippage = {..., 'slippage': {'enabled': False}}
strategy_no_slip = DynamicNNFXStrategy(config_no_slippage)
engine_no_slip = BacktestEngine(strategy=strategy_no_slip, slippage_model=None)
results_no_slip = engine_no_slip.run_backtest(...)

# Run backtest WITH slippage (realistic)
config_with_slippage = {..., 'slippage': {'enabled': True, 'model': 'fixed', 'params': {'fixed_pips': 0.5}}}
strategy_with_slip = DynamicNNFXStrategy(config_with_slippage)
slippage_model = create_slippage_model(strategy_with_slip.get_slippage_config())
engine_with_slip = BacktestEngine(strategy=strategy_with_slip, slippage_model=slippage_model)
results_with_slip = engine_with_slip.run_backtest(...)

# Compare results
print(f"Without Slippage: {results_no_slip['total_return']:.2%} return, {results_no_slip['win_rate']:.2%} win rate")
print(f"With Slippage:    {results_with_slip['total_return']:.2%} return, {results_with_slip['win_rate']:.2%} win rate")
print(f"Impact:           {results_no_slip['total_return'] - results_with_slip['total_return']:.2%} difference")
```

## Configuration in JSON Files

### Strategy Config JSON

```json
{
  "trigger": {"name": "TRIX", "params": [14]},
  "confirmation": {"name": "Aroon", "params": [20]},
  "baseline": {"name": "EMA", "params": [200]},
  "volume": {"name": "VolumeOscillator", "params": [5, 10]},
  "exit": {"name": "TRIX", "params": [14]},
  "atr_period": 14,
  "atr_multiplier": 1.5,
  "max_hold": 50,

  "slippage": {
    "enabled": true,
    "model": "volatility",
    "params": {
      "atr_multiplier": 0.1
    }
  }
}
```

### Loading from Config File

```python
import json
from pathlib import Path

# Load strategy config from JSON
config_path = Path("StrategyFactory/config/my_strategy.json")
with open(config_path) as f:
    strategy_config = json.load(f)

# Initialize strategy with slippage config
strategy = DynamicNNFXStrategy(strategy_config)

# Create slippage model
slippage_config = strategy.get_slippage_config()
slippage_model = create_slippage_model(slippage_config) if slippage_config.get('enabled') else None

# Run backtest
engine = BacktestEngine(strategy=strategy, slippage_model=slippage_model)
results = engine.run_backtest(...)
```

## Direct Model Usage

### Creating Models Programmatically

```python
from StrategyFactory.backtesting.slippage_models import (
    FixedSlippageModel,
    VolatilitySlippageModel,
    SessionSlippageModel
)
from datetime import datetime

# Fixed model
fixed_model = FixedSlippageModel(fixed_pips=0.5)
slippage = fixed_model.calculate_slippage(entry_price=1.1000)
print(f"Fixed slippage: {slippage} pips")

# Volatility model
vol_model = VolatilitySlippageModel(atr_multiplier=0.1)
slippage = vol_model.calculate_slippage(entry_price=1.1000, atr=0.0010)
print(f"Volatility slippage: {slippage} pips (ATR=0.0010)")

# Session model
session_model = SessionSlippageModel(
    asian_pips=0.2,
    london_pips=0.5,
    ny_pips=0.7,
    overlap_pips=1.0
)
timestamp = datetime(2024, 1, 15, 14, 0)  # 2 PM UTC (London-NY overlap)
slippage = session_model.calculate_slippage(entry_price=1.1000, timestamp=timestamp)
print(f"Session slippage: {slippage} pips (overlap)")
```

### Using Factory Function

```python
from StrategyFactory.backtesting.slippage_models import create_slippage_model

# Fixed model
config = {'model': 'fixed', 'fixed_pips': 0.5}
model = create_slippage_model(config)

# Volatility model
config = {'model': 'volatility', 'atr_multiplier': 0.1}
model = create_slippage_model(config)

# Session model
config = {
    'model': 'session',
    'asian_pips': 0.2,
    'london_pips': 0.5,
    'ny_pips': 0.7,
    'overlap_pips': 1.0
}
model = create_slippage_model(config)
```

## Testing

### Run Unit Tests

```bash
# Run all slippage model tests
python tests/unit/test_slippage_models.py

# Or use pytest
pytest tests/unit/test_slippage_models.py -v
```

### Test Coverage

1. **FixedSlippageModel**
   - Initialization with default/custom parameters
   - Validation of negative values
   - Slippage calculation (always returns fixed value)
   - Ignores entry_price, atr, timestamp parameters

2. **VolatilitySlippageModel**
   - Initialization with default/custom ATR multiplier
   - Slippage scales with ATR
   - Raises error when ATR is missing
   - Ignores entry_price and timestamp

3. **SessionSlippageModel**
   - Initialization with session-specific parameters
   - Session detection (Asian, London, NY, Overlap, Off-hours)
   - Slippage varies by session
   - Raises error when timestamp is missing

4. **Factory Function**
   - Creates all three model types
   - Case-insensitive model names
   - Default parameter handling
   - Error handling for invalid configs

### Run Integration Tests

```bash
# Test slippage integration with backtest engine
python tests/integration/test_slippage_backtest.py -v
```

Integration tests verify:
- Slippage applied at trade entry
- Slippage applied at trade exit
- Correct direction (worse fill for longs and shorts)
- Performance metrics reflect slippage impact

## Model Comparison

### When to Use Each Model

| Model | Best For | Complexity | Realism | Data Requirements |
|-------|----------|------------|---------|-------------------|
| **Fixed** | Initial testing, comparisons, FTMO challenges | Low | Low | None |
| **Volatility** | Production backtests, live simulation | Medium | High | ATR data |
| **Session** | Intraday strategies, session-specific trading | High | High | Timestamp data |

### Performance Impact Example

```python
# Example: EURUSD H1 backtest (2024)
# Strategy: TRIX + Aroon + EMA200 + Volume Oscillator

Without Slippage:
- Win Rate: 58.3%
- Profit Factor: 1.85
- Total Return: 45.2%

With Fixed Slippage (0.5 pips):
- Win Rate: 56.1% (-2.2%)
- Profit Factor: 1.72 (-0.13)
- Total Return: 38.7% (-6.5%)

With Volatility Slippage (ATR × 0.1):
- Win Rate: 55.4% (-2.9%)
- Profit Factor: 1.68 (-0.17)
- Total Return: 35.2% (-10.0%)

With Session Slippage:
- Win Rate: 56.8% (-1.5%)
- Profit Factor: 1.75 (-0.10)
- Total Return: 40.1% (-5.1%)
```

## NNFX Methodology Compliance

### Why Slippage Matters for NNFX

NNFX (No Nonsense Forex) methodology emphasizes realistic backtesting:

1. **Execution Reality** - Live trades rarely fill at signal price
2. **Broker Costs** - Spread and slippage reduce edge
3. **Strategy Robustness** - Good strategies tolerate execution costs
4. **Performance Expectations** - Realistic targets prevent disappointment

### Recommended NNFX Settings

```json
{
  "slippage": {
    "enabled": true,
    "model": "volatility",
    "params": {
      "atr_multiplier": 0.1
    }
  }
}
```

**Rationale:**
- Volatility model is most realistic
- 0.1 ATR multiplier balances conservativeness
- Accounts for varying market conditions
- Produces conservative, realistic results

### Conservative Approach

For FTMO challenges or high-risk-aversion scenarios:
```json
{
  "slippage": {
    "enabled": true,
    "model": "session",
    "params": {
      "asian_pips": 0.5,
      "london_pips": 1.0,
      "ny_pips": 1.5,
      "overlap_pips": 2.0
    }
  }
}
```

## Best Practices

### 1. Start Simple, Then Refine

```python
# Step 1: Test without slippage (baseline)
engine = BacktestEngine(strategy=strategy, slippage_model=None)

# Step 2: Add fixed slippage (conservative)
fixed_model = FixedSlippageModel(fixed_pips=0.5)
engine = BacktestEngine(strategy=strategy, slippage_model=fixed_model)

# Step 3: Test volatility-based (realistic)
vol_model = VolatilitySlippageModel(atr_multiplier=0.1)
engine = BacktestEngine(strategy=strategy, slippage_model=vol_model)
```

### 2. Validate Data Requirements

```python
# Check for ATR data (volatility model)
if config['slippage']['model'] == 'volatility':
    assert 'atr_period' in config, "ATR period required for volatility model"

# Check for timestamp data (session model)
if config['slippage']['model'] == 'session':
    assert data.index.name == 'time' or hasattr(data.index, 'hour'), \
        "Timestamp data required for session model"
```

### 3. Calibrate to Live Results

```python
# Compare backtest slippage to live execution
live_avg_slippage = 0.7  # From live trading records

# Adjust backtest model to match
config['slippage']['params']['fixed_pips'] = live_avg_slippage
```

### 4. Document Assumptions

```python
# Always document slippage assumptions in backtest reports
print(f"Backtest Configuration:")
print(f"  Slippage Model: {type(slippage_model).__name__}")
print(f"  Parameters: {slippage_model}")
print(f"  Rationale: Conservative estimate based on typical broker execution")
```

## Troubleshooting

### Issue: Slippage Not Applied

**Symptoms:** Results identical with/without slippage model

**Solutions:**
1. Verify slippage config has `"enabled": true`
2. Check that slippage_model is passed to BacktestEngine
3. Confirm model type is valid ('fixed', 'volatility', 'session')
4. Review logs: `logger.info(f"Slippage model enabled: {self.slippage_model}")`

### Issue: Volatility Model Raises Error

**Symptoms:** `ValueError: VolatilitySlippageModel requires atr parameter`

**Solutions:**
1. Ensure strategy config includes `'atr_period': 14`
2. Verify backtest data includes ATR column
3. Check that ATR is calculated in strategy before backtest
4. Test with fixed model first to isolate the issue

### Issue: Session Model Raises Error

**Symptoms:** `ValueError: SessionSlippageModel requires timestamp parameter`

**Solutions:**
1. Verify backtest data has datetime index
2. Check that timestamps are timezone-aware or naive UTC
3. Confirm data.index is pandas DatetimeIndex
4. Test with fixed model first to isolate the issue

### Issue: Slippage Too High/Low

**Symptoms:** Unrealistic results or no impact

**Solutions:**
1. Verify pip definition for your symbol (0.0001 for most pairs, 0.01 for JPY)
2. Check parameter ranges in `slippage_config.json`
3. Compare to live trading slippage records
4. Adjust ATR multiplier or fixed_pips values

### Issue: Negative Slippage Values

**Symptoms:** Trades improve with slippage (impossible)

**Solutions:**
1. Slippage is always applied against trade direction
2. Check that engine logic is correct (should add for longs, subtract for shorts)
3. Verify position direction detection logic
4. Review engine code: `apply_slippage_to_entry()` and `apply_slippage_to_exit()`

## API Reference

### SlippageModel (Base Class)

```python
class SlippageModel(ABC):
    @abstractmethod
    def calculate_slippage(
        self,
        entry_price: float,
        atr: Optional[float] = None,
        timestamp: Optional[datetime] = None
    ) -> float:
        """Calculate slippage in pips for a trade"""
```

### FixedSlippageModel

```python
class FixedSlippageModel(SlippageModel):
    def __init__(self, fixed_pips: float = 0.5)
    def calculate_slippage(...) -> float
```

**Parameters:**
- `fixed_pips` (float): Constant slippage in pips. Must be ≥ 0. Default: 0.5

### VolatilitySlippageModel

```python
class VolatilitySlippageModel(SlippageModel):
    def __init__(self, atr_multiplier: float = 0.1)
    def calculate_slippage(...) -> float
```

**Parameters:**
- `atr_multiplier` (float): ATR multiplier. Must be ≥ 0. Default: 0.1
- Returns: `atr * atr_multiplier`

**Requirements:**
- `atr` parameter must be provided to `calculate_slippage()`

### SessionSlippageModel

```python
class SessionSlippageModel(SlippageModel):
    def __init__(
        self,
        asian_pips: float = 0.2,
        london_pips: float = 0.5,
        ny_pips: float = 0.7,
        overlap_pips: float = 1.0
    )
    def calculate_slippage(...) -> float
```

**Parameters:**
- `asian_pips` (float): Slippage during Asian session (00:00-08:00 UTC). Default: 0.2
- `london_pips` (float): Slippage during London session (08:00-16:00 UTC). Default: 0.5
- `ny_pips` (float): Slippage during NY session (13:00-21:00 UTC). Default: 0.7
- `overlap_pips` (float): Slippage during London-NY overlap (13:00-16:00 UTC). Default: 1.0

**Requirements:**
- `timestamp` parameter must be provided to `calculate_slippage()`

### create_slippage_model (Factory Function)

```python
def create_slippage_model(config: dict) -> SlippageModel
```

**Config Structure:**
```python
{
    'model': str,  # 'fixed', 'volatility', or 'session'
    # Model-specific parameters (optional)
    'fixed_pips': float,      # For 'fixed' model
    'atr_multiplier': float,  # For 'volatility' model
    'asian_pips': float,      # For 'session' model
    'london_pips': float,
    'ny_pips': float,
    'overlap_pips': float
}
```

**Raises:**
- `ValueError`: If 'model' key is missing or model type is unknown

## See Also

- **Directives:** `directives/discovery_engine_master_directive.md`
- **Strategy Factory:** `StrategyFactory/backtesting/engine.py`
- **Configuration:** `StrategyFactory/config/slippage_config.json`
- **Testing:** `tests/unit/test_slippage_models.py`, `tests/integration/test_slippage_backtest.py`
- **News Calendar:** `docs/NEWS_CALENDAR_INTEGRATION.md` (combine with slippage for realism)
