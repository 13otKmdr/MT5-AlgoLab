# Custom Indicators Guide

## Overview

MT5-AlgoLab supports custom Python indicators that extend the built-in library without modifying core code. Custom indicators are automatically discovered from `~/.mt5algolab/indicators/` and appear alongside built-in indicators in discovery results.

**Use Cases:**
- Test proprietary indicator strategies
- Replicate specific NNFX methodologies (e.g., VP's custom indicators)
- Experiment with custom signal calculations
- Share indicators within your trading group

## 1. Setup

### Prerequisites
- MT5-AlgoLab installed and working
- Python 3.8+
- Built-in indicators working (run `DiscoveryEngine/health_check.py` to verify)

### User Directory Setup

The custom indicators directory is automatically created at:
```
~/.mt5algolab/indicators/
```

On Windows, this resolves to:
```
C:\Users\<YourUsername>\.mt5algolab\indicators\
```

**Note:** The directory is created automatically the first time you run discovery. You can also create it manually.

## 2. Creating Custom Indicators

### Method 1: Using the Template (Recommended)

1. **Copy the template:**
   ```bash
   cp templates/custom_indicator_template.py ~/.mt5algolab/indicators/MyIndicator.py
   ```

2. **Edit the file:**
   - Rename the class from `CustomIndicator` to your indicator name
   - Set the `name` property (uppercase, no spaces)
   - Set the `type` property (trigger, baseline, confirmation, or volume)
   - Implement the `calculate()` method with your logic

3. **Validate your implementation:**
   ```bash
   python ~/.mt5algolab/indicators/MyIndicator.py
   ```

### Method 2: Using the Example

1. **Copy the example:**
   ```bash
   cp examples/custom_indicators/MyCustomIndicator.py ~/.mt5algolab/indicators/
   ```

2. **Modify it** to implement your custom logic

### Indicator Requirements

Every custom indicator must:

1. **Inherit from BaseIndicator:**
   ```python
   from DiscoveryEngine.indicators.base import BaseIndicator

   class MyIndicator(BaseIndicator):
       pass
   ```

2. **Implement required properties:**
   ```python
   @property
   def name(self):
       return "MYINDICATOR"  # Uppercase, no spaces

   @property
   def type(self):
       return "trigger"  # One of: trigger, baseline, confirmation, volume
   ```

3. **Implement calculate() method:**
   ```python
   def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
       # Your calculation logic here
       # Must return numpy array same length as inputs
       return result_array
   ```

### Indicator Types

| Type | Purpose | Examples |
|------|---------|----------|
| `trigger` | Entry signals (momentum) | RSI, CCI, Stochastic |
| `baseline` | Trend filters | EMA, SMA, ALMA |
| `confirmation` | Trend confirmation | MACD |
| `volume` | Volume/volatility filters | ATR, Keltner |

**⚠️ CRITICAL:** Do NOT use RSI as a Trigger or Exit indicator. It generates zero-trade strategies. See `directives/DO_NOT_USE_RSI.md` for details.

## 3. Using Custom Indicators

### Auto-Discovery

Custom indicators are automatically loaded when you run discovery:

```bash
# Run discovery - custom indicators are included automatically
python execution/run_discovery.py --category crypto --timeframe H1
```

### Hot-Reload

If you add or modify custom indicators while MT5-AlgoLab is running, reload the registry:

```python
from DiscoveryEngine.indicators.registry import IndicatorRegistry

# Reload all indicators (built-in + custom)
count = IndicatorRegistry.reload()
print(f"Loaded {count} indicators")
```

### Verify Custom Indicators

Check if your indicator is registered:

```bash
python -c "from DiscoveryEngine.indicators.registry import IndicatorRegistry; IndicatorRegistry.load_all(); print(IndicatorRegistry.list_indicators())"
```

Look for your indicator name in the output.

## 4. Example Implementations

### Simple Moving Average

```python
from DiscoveryEngine.indicators.base import BaseIndicator
import numpy as np
import pandas as pd

class MySMA(BaseIndicator):
    @property
    def name(self):
        return "MYSMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=20, **kwargs):
        close = np.asarray(close)
        sma = pd.Series(close).rolling(window=period).mean().values
        return np.nan_to_num(sma, nan=0.0)
```

### Momentum Indicator

```python
from DiscoveryEngine.indicators.base import BaseIndicator
import numpy as np

class MyMomentum(BaseIndicator):
    @property
    def name(self):
        return "MYMOM"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        close = np.asarray(close)

        if len(close) < period:
            return np.zeros_like(close)

        # Calculate rate of change
        momentum = np.zeros_like(close)
        for i in range(period, len(close)):
            momentum[i] = close[i] - close[i - period]

        return momentum
```

### Using Custom Indicators in Config Files

Add your custom indicator to discovery configs:

```json
{
  "indicators": [
    {
      "name": "MYINDICATOR",
      "params": {"period": 14, "multiplier": 2.0}
    }
  ]
}
```

## 5. Troubleshooting

### Custom Indicator Not Showing Up

**Check 1:** Is the file in the right directory?
```bash
ls ~/.mt5algolab/indicators/
```

**Check 2:** Is it a valid Python file (.py extension)?
```bash
python ~/.mt5algolab/indicators/YourIndicator.py
```

**Check 3:** Does it inherit from BaseIndicator?
```python
from DiscoveryEngine.indicators.base import BaseIndicator
class YourIndicator(BaseIndicator):
    pass
```

**Check 4:** Is the name property unique and uppercase?
```python
@property
def name(self):
    return "YOURINDICATOR"  # Must be uppercase, no spaces
```

### ImportError on Module Load

**Symptom:** `ModuleNotFoundError: No module named 'DiscoveryEngine'`

**Solution:** Add project root to sys.path in your indicator:
```python
import sys
from pathlib import Path
project_root = Path.home() / 'Documents' / 'MT5-AlgoLab'
sys.path.insert(0, str(project_root))
```

### Wrong Output Length

**Symptom:** `ValueError: Output length mismatch`

**Solution:** Ensure calculate() returns array same length as inputs:
```python
def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
    result = np.zeros(len(close))  # Pre-allocate correct size
    # Your calculation...
    return result
```

### Division by Zero Errors

**Solution:** Add epsilon to denominators:
```python
rs = avg_gain / (avg_loss + 1e-10)  # Prevents division by zero
```

## 6. Performance Tips

1. **Use Vectorized Operations:** Avoid Python loops when possible
   ```python
   # Good: Vectorized
   sma = pd.Series(close).rolling(window=period).mean()

   # Slow: Python loop
   for i in range(len(close)):
       sma[i] = np.mean(close[i-period:i])
   ```

2. **Pre-allocate Arrays:** Initialize result array before calculations
   ```python
   result = np.zeros_like(close)
   ```

3. **Validate Inputs Early:** Check data length at start
   ```python
   if len(close) < period:
       return np.zeros_like(close)
   ```

4. **Handle NaN Values:** Clean up rolling calculation artifacts
   ```python
   result = np.nan_to_num(result, nan=0.0)
   ```

## 7. Advanced Usage

### Multiple Indicators in One File

You can define multiple indicator classes in one file:

```python
# ~/.mt5algolab/indicators/MyIndicators.py
class MyIndicator1(BaseIndicator):
    @property
    def name(self):
        return "MYIND1"

class MyIndicator2(BaseIndicator):
    @property
    def name(self):
        return "MYIND2"
```

Both will be auto-discovered.

### Parameter Validation

Add parameter validation in calculate():

```python
def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
    # Validate period
    if period < 2:
        raise ValueError("period must be >= 2")

    # Validate data length
    if len(close) < period:
        return np.zeros_like(close)

    # Your calculation...
```

### Custom Indicator Logging

Add logging for debugging:

```python
import logging
logger = logging.getLogger(__name__)

def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
    logger.info(f"Calculating {self.name} with period={period}")
    # Your calculation...
```

View logs during discovery:
```bash
python execution/run_discovery.py --category crypto 2>&1 | grep -i "yourindicator"
```

## FAQ

**Q: Can I use external libraries (TA-Lib, pandas-ta)?**
A: Yes, but they must be installed in your Python environment. Use try/except for graceful fallback:
```python
try:
    import talib
    HAS_TALIB = True
except ImportError:
    HAS_TALIB = False
```

**Q: Do custom indicators persist across restarts?**
A: Yes. Once placed in `~/.mt5algolab/indicators/`, they're loaded every time.

**Q: Can I override built-in indicators?**
A: No. Built-in indicators take precedence. Use unique names for custom indicators.

**Q: How many custom indicators can I add?**
A: No limit. Each indicator file is loaded independently. Performance depends on calculation complexity.

**Q: Can I share custom indicators with others?**
A: Yes. Share the `.py` file. Others can place it in their `~/.mt5algolab/indicators/` directory.

**Q: What if my indicator fails during calculation?**
A: The error is logged, and discovery continues with other indicators. The system won't crash.

**Q: Can I use custom indicators in StrategyFactory backtests?**
A: Yes, once registered, custom indicators work in both DiscoveryEngine and StrategyFactory.

## Next Steps

1. **Start Simple:** Copy `templates/custom_indicator_template.py` and modify it
2. **Validate Locally:** Run `python ~/.mt5algolab/indicators/YourIndicator.py` to test
3. **Run Discovery:** Execute `python execution/run_discovery.py --category crypto`
4. **Check Results:** Look for your indicator in discovery logs and output files
5. **Iterate:** Use hot-reload (`IndicatorRegistry.reload()`) for faster development

## Additional Resources

- **Template:** `templates/custom_indicator_template.py`
- **Example:** `examples/custom_indicators/MyCustomIndicator.py`
- **Base Interface:** `DiscoveryEngine/indicators/base.py`
- **Registry Code:** `DiscoveryEngine/indicators/registry.py`
- **Discovery Configs:** `DiscoveryEngine/config/*.json`
- **RSI Warning:** `directives/DO_NOT_USE_RSI.md`
