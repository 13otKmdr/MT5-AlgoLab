# DiscoveryEngine Indicator Architecture Analysis

**Document Version:** 1.0
**Last Updated:** 2025-02-02
**Author:** Auto-Claude (Subtask 1-2)

---

## Executive Summary

The DiscoveryEngine uses a plugin-based indicator architecture that enables:
- **Auto-discovery** of indicator implementations from multiple sources
- **Type safety** through abstract base classes
- **Hot-reloading** of custom indicators without application restart
- **Isolated calculation** using pure Python/NumPy operations
- **Unified interface** for all indicator types (trigger, baseline, confirmation, volume)

This document provides a comprehensive analysis of the architecture, integration points, data flow, and interface contracts.

---

## 1. Architecture Overview

### 1.1 Core Components

```
┌─────────────────────────────────────────────────────────────┐
│                     DiscoveryEngine                          │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────────┐      ┌──────────────────┐            │
│  │ IndicatorRegistry│◄─────┤  BaseIndicator   │            │
│  │  (Plugin System) │      │  (Abstract Base) │            │
│  └────────┬─────────┘      └──────────────────┘            │
│           │                                                    │
│           │ loads                                             │
│           │                                                    │
│           ├──────────────┬──────────────┬──────────────┐   │
│           │              │              │              │   │
│           ▼              ▼              ▼              ▼   │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌────────┐│
│  │  trigger/   │ │  baseline/  │ │  volume/    │ │  ~/    ││
│  │  *.py       │ │  *.py       │ │  *.py       │ │.mt5... ││
│  └─────────────┘ └─────────────┘ └─────────────┘ └────────┘│
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 Directory Structure

```
DiscoveryEngine/
├── indicators/
│   ├── __init__.py
│   ├── base.py              # Abstract BaseIndicator class
│   ├── registry.py          # Plugin discovery and loading
│   ├── library.py           # Shared utility functions
│   ├── trigger/             # Momentum/entry indicators
│   │   ├── adx.py
│   │   ├── cci.py
│   │   └── ...
│   ├── baseline/            # Trend filter indicators
│   │   ├── alma.py
│   │   ├── ema.py
│   │   └── ...
│   └── volume/              # Volume/volatility indicators
│       ├── bollinger_width.py
│       └── ...
└── bridge/
    └── mt5_client.py        # Integration point
```

### 1.3 Custom Indicator Directory

User indicators are loaded from:
```
~/.mt5algolab/indicators/
├── my_custom_indicator.py
└── another_indicator.py
```

---

## 2. BaseIndicator Interface Contract

### 2.1 Abstract Base Class

**Location:** `DiscoveryEngine/indicators/base.py`

```python
from abc import ABC, abstractmethod
import numpy as np

class BaseIndicator(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        """Unique name of the indicator"""
        pass

    @property
    @abstractmethod
    def type(self) -> str:
        """Type: trigger, baseline, confirmation, or volume"""
        pass

    @abstractmethod
    def calculate(self, open_p: np.ndarray, high: np.ndarray,
                  low: np.ndarray, close: np.ndarray,
                  volume: np.ndarray, **kwargs) -> np.ndarray:
        """
        Calculate the indicator.
        Returns numpy array of the same length as inputs.
        """
        pass
```

### 2.2 Required Properties

#### 2.2.1 `name` Property
- **Type:** `str`
- **Purpose:** Unique identifier for the indicator
- **Usage:** Case-insensitive lookup (registry stores uppercase)
- **Example:** `"ALMA"`, `"ADX"`, `"BollingerWidth"`

#### 2.2.2 `type` Property
- **Type:** `str`
- **Valid Values:** `"trigger"`, `"baseline"`, `"confirmation"`, `"volume"`
- **Purpose:** Categorization for discovery engine workflow
- **Mapping:**
  - `trigger` → Stage 1: Momentum/entry signals
  - `baseline` → Stage 3: Trend filters
  - `volume` → Stage 4: Volume/volatility filters
  - `confirmation` → Stage 2: Confirmation signals

#### 2.2.3 `calculate` Method
- **Parameters:**
  - `open_p: np.ndarray` - Open prices (note: `open_p` not `open` to avoid Python built-in conflict)
  - `high: np.ndarray` - High prices
  - `low: np.ndarray` - Low prices
  - `close: np.ndarray` - Close prices
  - `volume: np.ndarray` - Volume/tick volume
  - `**kwargs` - Indicator-specific parameters (e.g., `period=14`, `offset=0.85`)

- **Return:**
  - `np.ndarray` - Indicator values, same length as input arrays
  - Initial values may be `NaN` or `0` for warmup period

- **Constraints:**
  - Must handle warmup period (initial `NaN`/`0` values)
  - Must not modify input arrays
  - Must use vectorized NumPy operations for performance

---

## 3. Indicator Registry System

### 3.1 Registry Architecture

**Location:** `DiscoveryEngine/indicators/registry.py`

The `IndicatorRegistry` class is a singleton that manages all indicator plugins:

```python
class IndicatorRegistry:
    _indicators: Dict[str, Type[BaseIndicator]] = {}
    _loaded: bool = False

    USER_BASE_DIR = Path.home() / '.mt5algolab'
    USER_DIR = USER_BASE_DIR / 'indicators'
```

### 3.2 Discovery Process

#### 3.2.1 Built-in Indicators

```python
def load_all(cls):
    """Load all indicators (built-in + custom)"""
    # 1. Scan built-in directories
    categories = ['trigger', 'baseline', 'volume']
    for category in categories:
        category_path = current_dir / category
        for file_path in category_path.glob("*.py"):
            # Import module
            module = importlib.import_module(module_name)

            # Find BaseIndicator subclasses
            for name, obj in inspect.getmembers(module):
                if inspect.isclass(obj) and 'BaseIndicator' in [b.__name__ for b in obj.__mro__]:
                    # Instantiate to get name
                    instance = obj()
                    key = instance.name.upper()
                    cls._indicators[key] = obj
```

#### 3.2.2 Custom Indicators

```python
def _load_user_indicators(cls):
    """Load from ~/.mt5algolab/indicators/"""
    # 1. Scan user directory
    user_indicator_files = list(cls.USER_INDICATORS_DIR.glob("*.py"))

    # 2. Import each file
    for file_path in user_indicator_files:
        spec = importlib.util.spec_from_file_location(module_name, file_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # 3. Validate and register
        for name, obj in inspect.getmembers(module):
            is_valid, error_msg = cls._validate_indicator_class(obj, module_name)
            if is_valid:
                instance = obj()
                key = instance.name.upper()
                cls._indicators[key] = obj
```

### 3.3 Validation Process

Custom indicators are validated before registration:

```python
def _validate_indicator_class(cls, indicator_class, module_name: str) -> tuple[bool, str]:
    """Validate all required properties and methods"""
    # 1. Check BaseIndicator inheritance
    if 'BaseIndicator' not in [b.__name__ for b in indicator_class.__mro__]:
        return False, "Class does not inherit from BaseIndicator"

    # 2. Try to instantiate
    instance = indicator_class()

    # 3. Check 'name' property
    if not hasattr(instance, 'name') or not isinstance(instance.name, str):
        return False, "Missing or invalid 'name' property"

    # 4. Check 'type' property
    if instance.type not in ['trigger', 'baseline', 'confirmation', 'volume']:
        return False, f"Invalid 'type' property: {instance.type}"

    # 5. Check 'calculate' method
    if not hasattr(instance, 'calculate') or not callable(instance.calculate):
        return False, "Missing or invalid 'calculate' method"

    return True, ""
```

### 3.4 Registry API

#### 3.4.1 Load All Indicators
```python
IndicatorRegistry.load_all()
```

#### 3.4.2 Get Indicator Class
```python
IndicatorClass = IndicatorRegistry.get_indicator("ALMA")
```

#### 3.4.3 List All Indicators
```python
all_names = IndicatorRegistry.list_indicators()
# Returns: ['ALMA', 'ADX', 'EMA', 'BollingerWidth', ...]
```

#### 3.4.4 Reload Registry
```python
count = IndicatorRegistry.reload()
# Useful for hot-reloading custom indicators without restart
```

---

## 4. Implementation Patterns

### 4.1 Standard Implementation Pattern

**Example:** `DiscoveryEngine/indicators/baseline/alma.py`

```python
from ..base import BaseIndicator
import numpy as np

class ALMA(BaseIndicator):
    @property
    def name(self):
        return "ALMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume,
                  period=9, offset=0.85, sigma=6, **kwargs):
        # Calculate indicator
        m = offset * (period - 1)
        s = period / sigma
        result = np.zeros_like(close)
        weights = np.zeros(period)

        for i in range(period):
            weights[i] = np.exp(-((i - m) ** 2) / (2 * s * s))
        weights /= weights.sum()

        for i in range(period - 1, len(close)):
            result[i] = np.dot(close[i - period + 1:i + 1], weights)

        return result
```

### 4.2 Pattern Analysis

#### 4.2.1 Import Conventions
```python
from ..base import BaseIndicator  # Relative import
import numpy as np                 # Required for calculations
import pandas as pd                # Optional, for rolling operations
```

#### 4.2.2 Property Definitions
```python
@property
def name(self):
    return "INDICATOR_NAME"  # Static string, no calculation

@property
def type(self):
    return "trigger"  # One of: trigger, baseline, confirmation, volume
```

#### 4.2.3 Calculate Method Signature
```python
def calculate(self, open_p, high, low, close, volume,
              period=14, **kwargs):
    # open_p, high, low, close, volume: Always present
    # period, offset, sigma: Indicator-specific defaults
    # **kwargs: Additional parameters passed by caller
```

#### 4.2.4 Calculation Patterns

**Pattern A: Using pandas rolling (simple)**
```python
def calculate(self, open_p, high, low, close, volume, period=20, **kwargs):
    sma = pd.Series(close).rolling(period).mean().values
    return sma
```

**Pattern B: Using NumPy (vectorized)**
```python
def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
    result = np.zeros_like(close)
    for i in range(period - 1, len(close)):
        result[i] = np.mean(close[i - period + 1:i + 1])
    return result
```

**Pattern C: Using shared library functions**
```python
from ..library import IndicatorLibrary

def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
    atr = IndicatorLibrary.atr(high, low, close, period)
    return atr
```

### 4.3 Parameter Handling

Indicators must handle parameters flexibly:

```python
def calculate(self, open_p, high, low, close, volume,
              period=14,          # Default value
              offset=0.85,        # Default value
              **kwargs):          # Accept additional params
    # Extract params from kwargs if needed
    custom_param = kwargs.get('custom_param', default_value)
```

### 4.4 Warmup Period Handling

Indicators should handle initial warmup period gracefully:

```python
def calculate(self, open_p, high, low, close, volume, period=20, **kwargs):
    result = np.zeros_like(close)  # Initialize with zeros

    # Alternative: Initialize with NaN
    # result = np.full_like(close, np.nan)

    # Only calculate after warmup period
    for i in range(period - 1, len(close)):
        result[i] = ...  # Calculate

    return result
```

---

## 5. Integration Points

### 5.1 MT5 Client Integration

**Location:** `DiscoveryEngine/bridge/mt5_client.py`

The MT5Client uses indicators for data retrieval:

```python
class MT5Client:
    def __init__(self):
        # Load registry on init
        IndicatorRegistry.load_all()
        logger.info(f"Loaded {len(IndicatorRegistry.list_indicators())} indicators")

    def get_indicator_data(self, symbol: str, timeframe: str,
                          name: str, params: Any, count: int) -> Optional[np.ndarray]:
        """
        Get indicator data using Plugin Architecture
        """
        # 1. Look up indicator class
        IndicatorClass = IndicatorRegistry.get_indicator(name.upper())

        if IndicatorClass:
            # 2. Instantiate
            indicator = IndicatorClass()

            # 3. Fetch OHLCV data
            df = self.get_price_data(symbol, timeframe, count + 200)

            # 4. Prepare kwargs
            kwargs = {
                'open_p': df['open'].values,
                'high': df['high'].values,
                'low': df['low'].values,
                'close': df['close'].values,
                'volume': df['tick_volume'].values,
            }
            kwargs.update(params)  # Add indicator-specific params

            # 5. Calculate
            data = indicator.calculate(**kwargs)

            # 6. Return last 'count' values (trim warmup)
            return data[-count:]

        return None
```

### 5.2 Discovery Engine Integration

The discovery engine uses indicators in multi-stage workflow:

```
Stage 1 (Trigger)     → Registry.get_indicator(trigger_name)
Stage 2 (Confirmation) → Registry.get_indicator(confirmation_name)
Stage 3 (Baseline)     → Registry.get_indicator(baseline_name)
Stage 4 (Volume)       → Registry.get_indicator(volume_name)
```

### 5.3 Data Flow Diagram

```
┌─────────────────┐
│ DiscoveryEngine │
│                 │  1. Load Registry
│   (Analyzer)    │────────┐
└────────┬────────┘        │
         │                 ▼
         │         ┌──────────────────┐
         │         │ IndicatorRegistry │
         │         └────────┬─────────┘
         │                  │
         │  2. Get Indicator│
         │                  │
         ▼                  ▼
┌─────────────────┐   ┌──────────────┐
│  MT5Client      │   │ Indicator    │
│                 │   │ Class        │
└────────┬────────┘   └──────┬───────┘
         │                   │
         │ 3. Get Price Data │
         │                   │
         ▼                   ▼
┌─────────────────┐   ┌──────────────┐
│  OHLCV Data     │   │ calculate()  │
│  (NumPy arrays) │───│              │
└─────────────────┘   └──────┬───────┘
                              │
         4. Calculate         │
         Indicator Values     ▼
                              └──────────────┐
                                             │
         ┌───────────────────────────────────┘
         │
         ▼
┌─────────────────┐
│ Indicator Values│
│ (NumPy array)   │
└─────────────────┘
```

---

## 6. Type System

### 6.1 Indicator Types

#### 6.1.1 Trigger Indicators
- **Purpose:** Generate entry signals based on momentum
- **Examples:** ADX, CCI, CMO, DMI, Aroon
- **Location:** `DiscoveryEngine/indicators/trigger/`
- **Discovery Stage:** Stage 1

#### 6.1.2 Baseline Indicators
- **Purpose:** Filter trend direction
- **Examples:** ALMA, EMA, SMA, Hull MA, KAMA
- **Location:** `DiscoveryEngine/indicators/baseline/`
- **Discovery Stage:** Stage 3

#### 6.1.3 Volume Indicators
- **Purpose:** Filter based on volume/volatility
- **Examples:** Bollinger Width, Chaikin Money Flow, Keltner Width
- **Location:** `DiscoveryEngine/indicators/volume/`
- **Discovery Stage:** Stage 4

#### 6.1.4 Confirmation Indicators
- **Purpose:** Confirm entry signals
- **Currently:** No built-in implementations
- **Location:** `DiscoveryEngine/indicators/confirmation/` (if exists)
- **Discovery Stage:** Stage 2

### 6.2 Type Validation

The registry enforces type validation:

```python
valid_types = ['trigger', 'baseline', 'confirmation', 'volume']
if type_value not in valid_types:
    return False, f"'type' property must be one of {valid_types}, got: '{type_value}'"
```

---

## 7. Error Handling

### 7.1 Registry Loading Errors

**Missing Directory:**
```python
if not category_path.exists():
    logger.debug(f"Category directory not found: {category_path}")
    continue  # Skip gracefully
```

**Import Failures:**
```python
try:
    module = importlib.import_module(module_name)
except Exception as e:
    logger.error(f"Failed to load {module_name}: {e}")
    continue  # Continue loading other indicators
```

**Instantiation Failures:**
```python
try:
    instance = obj()
except Exception as ex:
    logger.error(f"Failed to instantiate {name}: {ex}")
    continue  # Skip this indicator
```

### 7.2 Validation Errors

Custom indicators that fail validation are logged with detailed error messages:

```python
if not is_valid:
    logger.error(f"✗ Invalid custom indicator '{name}' in {module_name}:")
    logger.error(f"  Reason: {error_msg}")
    logger.error(f"  File: {file_path}")
    logger.error(f"  Hint: Ensure your indicator class has all required properties")
```

### 7.3 Name Conflicts

Duplicate indicator names are detected and skipped:

```python
if key in cls._indicators:
    logger.warning(f"⚠ Indicator name conflict: '{key}' already exists")
    logger.warning(f"  Original class: {cls._indicators[key].__name__}")
    logger.warning(f"  Duplicate class: {name}")
    continue  # Skip duplicate
```

---

## 8. Performance Considerations

### 8.1 Lazy Loading

Registry uses lazy loading pattern:

```python
def get_indicator(cls, name: str):
    if not cls._loaded:
        cls.load_all()  # Load only when first accessed
    return cls._indicators.get(name.upper())
```

### 8.2 Vectorized Calculations

Indicators should use NumPy vectorization:

**✅ Good (Vectorized):**
```python
result = np.zeros_like(close)
for i in range(period - 1, len(close)):
    result[i] = np.dot(close[i - period + 1:i + 1], weights)
```

**❌ Bad (Scalar loop):**
```python
result = []
for i in range(len(close)):
    value = 0
    for j in range(period):
        value += close[i - j] * weights[j]
    result.append(value)
```

### 8.3 Memory Efficiency

The registry stores **classes**, not instances:

```python
cls._indicators[key] = obj  # Store class, not instance
# Instantiate only when needed:
indicator = IndicatorClass()  # On-demand instantiation
```

---

## 9. Testing Strategy

### 9.1 Unit Testing Pattern

```python
import numpy as np
from DiscoveryEngine.indicators.baseline.alma import ALMA

def test_alma():
    # Create test data
    close = np.random.randn(100) * 10 + 100

    # Instantiate
    indicator = ALMA()

    # Test properties
    assert indicator.name == "ALMA"
    assert indicator.type == "baseline"

    # Test calculation
    result = indicator.calculate(
        open_p=np.zeros_like(close),
        high=close + 1,
        low=close - 1,
        close=close,
        volume=np.ones_like(close),
        period=9
    )

    # Verify output
    assert len(result) == len(close)
    assert result[0:8].sum() == 0  # Warmup period zeros
```

### 9.2 Integration Testing Pattern

```python
from DiscoveryEngine.indicators.registry import IndicatorRegistry

def test_registry():
    # Load registry
    IndicatorRegistry.load_all()

    # Test lookup
    alma_class = IndicatorRegistry.get_indicator("ALMA")
    assert alma_class is not None

    # Test instantiation
    indicator = alma_class()
    assert indicator.name == "ALMA"

    # Test calculation
    close = np.random.randn(100) * 10 + 100
    result = indicator.calculate(
        open_p=np.zeros_like(close),
        high=close + 1,
        low=close - 1,
        close=close,
        volume=np.ones_like(close),
        period=9
    )
    assert len(result) == len(close)
```

---

## 10. Best Practices

### 10.1 Implementation Guidelines

1. **Always inherit from BaseIndicator**
   ```python
   class MyIndicator(BaseIndicator):
   ```

2. **Use `open_p` not `open`**
   ```python
   def calculate(self, open_p, high, low, close, volume, **kwargs):
   ```

3. **Provide sensible defaults**
   ```python
   def calculate(self, open_p, high, low, close, volume,
                 period=14, offset=0.85, **kwargs):
   ```

4. **Handle warmup period**
   ```python
   result = np.zeros_like(close)  # Initialize with zeros
   # Start calculating from index (period - 1)
   ```

5. **Use vectorized operations**
   ```python
   # Use NumPy/Pandas, not Python loops
   sma = pd.Series(close).rolling(period).mean().values
   ```

6. **Accept `**kwargs` for flexibility**
   ```python
   def calculate(self, ..., **kwargs):
       # Allows caller to pass additional params
   ```

### 10.2 Naming Conventions

- **Class names:** PascalCase (e.g., `ALMA`, `BollingerWidth`)
- **File names:** snake_case (e.g., `bollinger_width.py`)
- **Indicator names:** Property returns string (e.g., `"ALMA"`, `"BollingerWidth"`)

### 10.3 Documentation

```python
class ALMA(BaseIndicator):
    """Arnaud Legoux Moving Average

    A adaptive moving average that reduces lag while maintaining smoothness.

    Parameters:
        period (int): Lookback period (default: 9)
        offset (float): Offset value 0-1 (default: 0.85)
        sigma (float): Sigma value (default: 6)
    """

    @property
    def name(self):
        return "ALMA"
```

---

## 11. Common Pitfalls

### 11.1 Name Collision with Python Built-ins

**❌ Wrong:**
```python
def calculate(self, open, high, low, close, volume, **kwargs):
    # 'open' shadows Python built-in open()
```

**✅ Correct:**
```python
def calculate(self, open_p, high, low, close, volume, **kwargs):
    # 'open_p' avoids conflict
```

### 11.2 Forgetting `**kwargs`

**❌ Wrong:**
```python
def calculate(self, open_p, high, low, close, volume, period=14):
    # Caller cannot pass additional params
```

**✅ Correct:**
```python
def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
    # Flexible parameter handling
```

### 11.3 Not Returning Full-Length Array

**❌ Wrong:**
```python
def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
    # Only returns values after warmup
    return close[period-1:]  # Wrong length!
```

**✅ Correct:**
```python
def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
    result = np.zeros_like(close)  # Full length
    result[period-1:] = calculate_values()
    return result
```

### 11.4 Modifying Input Arrays

**❌ Wrong:**
```python
def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
    close[0] = 0  # Modifies input!
```

**✅ Correct:**
```python
def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
    result = close.copy()  # Create copy
    result[0] = 0  # Modify copy
```

---

## 12. Migration Path for MT5 Indicators

### 12.1 MT5 Indicator Structure

```mql5
// MT5 indicator
int OnCalculate(const int rates_total,
                const int prev_calculated,
                const datetime &time[],
                const double &open[],
                const double &high[],
                const double &low[],
                const double &close[],
                const long &tick_volume[],
                const long &volume[],
                const int &spread[])
{
    // Calculation logic
}
```

### 12.2 Porting to Python

**Step 1: Create class structure**
```python
from ..base import BaseIndicator
import numpy as np

class MyIndicator(BaseIndicator):
    @property
    def name(self):
        return "MyIndicator"

    @property
    def type(self):
        return "trigger"  # or baseline, volume, confirmation
```

**Step 2: Port calculation logic**
```python
    def calculate(self, open_p, high, low, close, volume,
                  period=14, **kwargs):
        # Convert MT5 logic to NumPy
        result = np.zeros_like(close)

        # Port algorithm
        for i in range(period - 1, len(close)):
            # MT5: close[i]
            # Python: close[i]
            result[i] = ...

        return result
```

**Step 3: Add to appropriate directory**
```bash
# Trigger indicator
cp my_indicator.py DiscoveryEngine/indicators/trigger/

# Baseline indicator
cp my_indicator.py DiscoveryEngine/indicators/baseline/

# Volume indicator
cp my_indicator.py DiscoveryEngine/indicators/volume/
```

**Step 4: Test**
```python
# Test loading
from DiscoveryEngine.indicators.registry import IndicatorRegistry
IndicatorRegistry.load_all()
IndicatorClass = IndicatorRegistry.get_indicator("MyIndicator")
assert IndicatorClass is not None

# Test calculation
indicator = IndicatorClass()
close = np.random.randn(100) * 10 + 100
result = indicator.calculate(
    open_p=np.zeros_like(close),
    high=close + 1,
    low=close - 1,
    close=close,
    volume=np.ones_like(close)
)
assert len(result) == len(close)
```

---

## 13. Summary and Key Takeaways

### 13.1 Architecture Strengths

1. **Plugin-based:** Zero-configuration discovery of indicators
2. **Type-safe:** Abstract base class enforces interface contract
3. **Extensible:** Easy to add custom indicators
4. **Hot-reload:** Reload registry without application restart
5. **Isolated:** Pure Python/NumPy, no MT5 dependency
6. **Performant:** Vectorized calculations, lazy loading

### 13.2 Key Integration Points

1. **MT5Client.get_indicator_data()** - Primary consumer
2. **DiscoveryEngine analyzers** - Multi-stage workflow
3. **Registry.load_all()** - Initialization point
4. **Registry.get_indicator()** - Lookup mechanism

### 13.3 Data Flow Summary

```
OHLCV Data → MT5Client → Indicator.calculate() → NumPy Array → DiscoveryEngine
```

### 13.4 Essential Requirements

For a valid indicator implementation:

1. ✅ Inherit from `BaseIndicator`
2. ✅ Implement `name` property (unique string)
3. ✅ Implement `type` property (trigger/baseline/confirmation/volume)
4. ✅ Implement `calculate` method (OHLCV + **kwargs → np.ndarray)
5. ✅ Return array same length as inputs
6. ✅ Handle warmup period gracefully

---

## Appendix A: Indicator Examples

### A.1 Simple Moving Average (Baseline)

```python
from ..base import BaseIndicator
import numpy as np
import pandas as pd

class SMA(BaseIndicator):
    @property
    def name(self):
        return "SMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=20, **kwargs):
        return pd.Series(close).rolling(period).mean().values
```

### A.2 Average True Range (Volume/Volatility)

```python
from ..base import BaseIndicator
import numpy as np
import pandas as pd

class ATR(BaseIndicator):
    @property
    def name(self):
        return "ATR"

    @property
    def type(self):
        return "volume"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        tr1 = high - low
        tr2 = np.abs(high - np.roll(close, 1))
        tr3 = np.abs(low - np.roll(close, 1))
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        return pd.Series(tr).rolling(period).mean().values
```

### A.3 Custom Indicator (User Directory)

```python
# ~/.mt5algolab/indicators/my_indicator.py
from sys import path
path.append('/path/to/DiscoveryEngine/indicators')
from base import BaseIndicator
import numpy as np

class MyCustomIndicator(BaseIndicator):
    @property
    def name(self):
        return "MyCustomIndicator"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume,
                  period=14, threshold=0.5, **kwargs):
        # Custom calculation logic
        result = np.zeros_like(close)

        for i in range(period - 1, len(close)):
            momentum = close[i] - close[i - period]
            result[i] = 1 if momentum > threshold else -1

        return result
```

---

## Appendix B: Registry State Example

```python
# After loading
{
    'ALMA': <class 'baseline.alma.ALMA'>,
    'ADX': <class 'trigger.adx.ADX'>,
    'SMA': <class 'baseline.sma.SMA'>,
    'EMA': <class 'baseline.ema.EMA'>,
    'BollingerWidth': <class 'volume.bollinger_width.BollingerWidth'>,
    'ATR': <class 'volume.atr.ATR'>,
    'MyCustomIndicator': <class 'my_indicator.MyCustomIndicator'>,
    # ... more indicators
}
```

---

## Appendix C: Reference Documentation

- **Base Indicator:** `DiscoveryEngine/indicators/base.py`
- **Registry:** `DiscoveryEngine/indicators/registry.py`
- **Integration:** `DiscoveryEngine/bridge/mt5_client.py`
- **Examples:** `DiscoveryEngine/indicators/{trigger,baseline,volume}/*.py`

---

**End of Document**
