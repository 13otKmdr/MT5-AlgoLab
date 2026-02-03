# Existing Python Indicator Patterns

**Reference:** `execution/indicators_library.py`

This document catalogs all existing Python indicator implementations, their patterns, naming conventions, and numpy usage examples to guide MT5-to-Python porting efforts.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Implementation Patterns](#implementation-patterns)
3. [Indicator Categories](#indicator-categories)
4. [Indicator Catalog (48 Indicators)](#indicator-catalog)
5. [Numpy/Pandas Patterns](#numpypandas-patterns)
6. [Testing Patterns](#testing-patterns)
7. [Porting Guidelines](#porting-guidelines)

---

## Architecture Overview

### Class Structure

```python
class IndicatorLibrary:
    """Library of custom trading indicators"""

    @staticmethod
    def indicator_name(prices: np.ndarray, ...) -> np.ndarray:
        """Indicator description"""
        # Implementation
        return result
```

**Key Principles:**
- All methods are `@staticmethod` (no instance state)
- Input: Always `np.ndarray` for price/volume data
- Output: Always `np.ndarray` with same length as input
- Pure functions (no side effects)

### Data Types

| Input | Type | Description |
|-------|------|-------------|
| `prices` | `np.ndarray` | Close prices (primary series) |
| `high` | `np.ndarray` | High prices |
| `low` | `np.ndarray` | Low prices |
| `close` | `np.ndarray` | Close prices (alternative name) |
| `volume` | `np.ndarray` | Trading volume |

### Parameter Conventions

```python
period: int = 14      # Lookback period
fast: int = 12        # Fast EMA period
slow: int = 26        # Slow EMA period
signal: int = 9       # Signal line period
std_dev: float = 2.0  # Standard deviation multiplier
```

---

## Implementation Patterns

### Pattern 1: Pandas Rolling Operations

**Use when:** Simple rolling window calculations (SMA, STD, MAX, MIN)

```python
def sma(prices: np.ndarray, period: int = 14) -> np.ndarray:
    """Simple Moving Average"""
    return pd.Series(prices).rolling(window=period).mean().values
```

**Common rolling methods:**
- `.mean()` - Average
- `.std()` - Standard deviation
- `.max()` / `.min()` - Extremes
- `.sum()` - Sum
- `.rolling(period)` - Window size

### Pattern 2: Pandas EWM Operations

**Use when:** Exponential smoothing (EMA, MACD)

```python
def ema(prices: np.ndarray, period: int = 14) -> np.ndarray:
    """Exponential Moving Average"""
    return pd.Series(prices).ewm(span=period, adjust=False).mean().values
```

**Key points:**
- `adjust=False` matches standard EMA calculation
- `span` is the smoothing factor (N-period EMA)
- Always chain `.mean().values` to get numpy array

### Pattern 3: Vectorized Numpy Operations

**Use when:** Element-wise operations on entire arrays

```python
def roc(prices: np.ndarray, period: int = 12) -> np.ndarray:
    """Rate of Change"""
    prev_prices = np.roll(prices, period)
    roc = np.zeros_like(prices, dtype=np.float64)

    # Safe division with mask
    mask = (prev_prices != 0) & (~np.isnan(prev_prices))
    mask[:period] = False

    roc[mask] = ((prices[mask] - prev_prices[mask]) / prev_prices[mask]) * 100
    return roc
```

**Common numpy functions:**
- `np.roll(arr, n)` - Shift array by n periods
- `np.abs(arr)` - Absolute value
- `np.where(condition, x, y)` - Conditional selection
- `np.zeros_like(arr)` - Create zero array with same shape
- `np.maximum(a, b)` / `np.minimum(a, b)` - Element-wise max/min

### Pattern 4: Custom Weighted Moving Average

**Use when:** Non-standard weighting schemes

```python
def alma(prices: np.ndarray, period: int = 9, offset: float = 0.85, sigma: int = 6) -> np.ndarray:
    """Arnaud Legoux Moving Average"""
    m = offset * (period - 1)
    s = period / sigma
    result = np.zeros_like(prices)
    weights = np.zeros(period)

    # Calculate Gaussian weights
    for i in range(period):
        weights[i] = np.exp(-((i - m) ** 2) / (2 * s * s))
    weights /= weights.sum()

    # Apply weights to rolling window
    for i in range(period - 1, len(prices)):
        result[i] = np.dot(prices[i - period + 1:i + 1], weights)
    return result
```

### Pattern 5: Multi-Step EMA Calculations

**Use when:** Triple/Double smoothed indicators (TEMA, DEMA, TRIX)

```python
def tema(prices: np.ndarray, period: int = 14) -> np.ndarray:
    """Triple Exponential Moving Average"""
    ema1 = pd.Series(prices).ewm(span=period, adjust=False).mean().values
    ema2 = pd.Series(ema1).ewm(span=period, adjust=False).mean().values
    ema3 = pd.Series(ema2).ewm(span=period, adjust=False).mean().values
    return 3 * ema1 - 3 * ema2 + ema3
```

### Pattern 6: Safe Division with Masking

**Use when:** Avoiding division by zero

```python
def williams_r(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
    """Williams %R"""
    highest_high = pd.Series(high).rolling(window=period).max().values
    lowest_low = pd.Series(low).rolling(window=period).min().values

    numerator = (highest_high - close) * -100
    denominator = highest_high - lowest_low

    # Initialize with default value for cases where denominator is 0
    williams = np.full_like(close, -50.0, dtype=np.float64)

    # Perform division where safe
    mask = (denominator != 0) & (~np.isnan(denominator))
    williams[mask] = numerator[mask] / denominator[mask]

    # Match original behavior: values before period are 0
    williams[:period-1] = 0.0

    return williams
```

**Key points:**
- Initialize with default value (not NaN)
- Use mask for safe division
- Handle warmup period explicitly

### Pattern 7: OHLC Array Operations

**Use when:** Indicator requires high/low/close data

```python
def atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
    """Average True Range"""
    tr1 = high - low
    tr2 = np.abs(high - np.roll(close, 1))
    tr3 = np.abs(low - np.roll(close, 1))
    tr = np.maximum(tr1, np.maximum(tr2, tr3))
    return pd.Series(tr).rolling(period).mean().values
```

### Pattern 8: Vectorized Stochastic Calculation

**Use when:** Normalizing values to 0-100 range

```python
def stochastic(high: np.ndarray, low: np.ndarray, close: np.ndarray, k_period: int = 14) -> np.ndarray:
    """Stochastic %K"""
    highest_high = pd.Series(high).rolling(window=k_period).max().values
    lowest_low = pd.Series(low).rolling(window=k_period).min().values

    numerator = (close - lowest_low) * 100
    denominator = highest_high - lowest_low

    # Initialize with default value
    stoch_k = np.full_like(close, 50.0, dtype=np.float64)

    # Perform division where safe
    mask = (denominator != 0) & (~np.isnan(denominator))
    stoch_k[mask] = numerator[mask] / denominator[mask]

    # Warmup period
    stoch_k[:k_period-1] = 0.0

    return stoch_k
```

---

## Indicator Categories

### 1. Trend Indicators (13)

| Indicator | Parameters | Description |
|-----------|------------|-------------|
| `alma` | period, offset, sigma | Arnaud Legoux Moving Average |
| `jma` | period, phase | Jurik Moving Average (simplified) |
| `tema` | period | Triple Exponential Moving Average |
| `dema` | period | Double Exponential Moving Average |
| `kama` | period, fast, slow | Kaufman Adaptive Moving Average |
| `hull_ma` | period | Hull Moving Average |
| `zlema` | period | Zero Lag Exponential Moving Average |
| `t3` | period, vfactor | T3 Moving Average |
| `vwma` | period, volume | Volume Weighted Moving Average |
| `smma` | period | Smoothed Moving Average |
| `ema` | period | Exponential Moving Average |
| `sma` | period | Simple Moving Average |

**Helper:** `_wma(period)` - Internal weighted moving average

### 2. Momentum Indicators (12)

| Indicator | Parameters | Description |
|-----------|------------|-------------|
| `impulse_macd` | fast, slow, signal | Impulse MACD (histogram) |
| `trix` | period | TRIX - Triple Exponential Average |
| `rsi` | period | Relative Strength Index |
| `stochastic` | high, low, close, k_period | Stochastic %K |
| `williams_r` | high, low, close, period | Williams %R |
| `cci` | high, low, close, period | Commodity Channel Index |
| `mfi` | high, low, close, volume, period | Money Flow Index |
| `roc` | period | Rate of Change |
| `momentum` | period | Momentum |
| `qqe` | period | Quantitative Qualitative Estimation |
| `ppo` | fast, slow | Percentage Price Oscillator |
| `ultimate_oscillator` | high, low, close | Ultimate Oscillator |

### 3. Volatility Indicators (8)

| Indicator | Parameters | Description |
|-----------|------------|-------------|
| `atr` | high, low, close, period | Average True Range |
| `bb_width` | period, std_dev | Bollinger Bands Width |
| `keltner_width` | high, low, close, period | Keltner Channel Width |
| `chaikin_volatility` | high, low, period | Chaikin Volatility |
| `historical_volatility` | period | Historical Volatility |
| `ulcer_index` | period | Ulcer Index |
| `mass_index` | high, low, period | Mass Index |
| `donchian_width` | high, low, period | Donchian Channel Width |

### 4. Oscillators & Others (16)

| Indicator | Parameters | Description |
|-----------|------------|-------------|
| `aroon` | high, low, period | Aroon Oscillator |
| `adx` | high, low, close, period | Average Directional Index |
| `dmi` | high, low, close, period | Directional Movement Index |
| `vortex` | high, low, close, period | Vortex Indicator |
| `cmf` | high, low, close, volume, period | Chaikin Money Flow |
| `obv` | close, volume | On Balance Volume |
| `fisher_transform` | high, low, period | Fisher Transform |
| `schaff_trend` | fast, slow, cycle | Schaff Trend Cycle |
| `elder_ray_bull` | high, close, period | Elder Ray Bull Power |
| `elder_ray_bear` | low, close, period | Elder Ray Bear Power |
| `awesome_oscillator` | high, low | Awesome Oscillator |
| `klinger_oscillator` | high, low, close, volume | Klinger Oscillator |
| `volume_oscillator` | volume, fast, slow | Volume Oscillator |
| `wae` | high, low, close, sensitivity, fast, slow, channel, mult | Waddah Attar Explosion |
| `waddah_attar_explosion` | close, sensitivity | WAE (close-only alias) |
| `schaff_trend_cycle` | close, period, fast, slow | Schaff Trend Cycle (normalized) |

---

## Indicator Catalog

### Trend Indicators

#### ALMA (Arnaud Legoux Moving Average)
```python
@staticmethod
def alma(prices: np.ndarray, period: int = 9, offset: float = 0.85, sigma: int = 6) -> np.ndarray:
    """Arnaud Legoux Moving Average"""
    m = offset * (period - 1)
    s = period / sigma
    result = np.zeros_like(prices)
    weights = np.zeros(period)

    for i in range(period):
        weights[i] = np.exp(-((i - m) ** 2) / (2 * s * s))
    weights /= weights.sum()

    for i in range(period - 1, len(prices)):
        result[i] = np.dot(prices[i - period + 1:i + 1], weights)
    return result
```

**Pattern:** Gaussian-weighted moving average using custom dot product calculation

---

#### JMA (Jurik Moving Average - Simplified)
```python
@staticmethod
def jma(prices: np.ndarray, period: int = 14, phase: int = 0) -> np.ndarray:
    """Jurik Moving Average (Simplified)"""
    alpha = 2 / (period + 1)
    jma = np.zeros_like(prices)
    jma[0] = prices[0]
    for i in range(1, len(prices)):
        jma[i] = alpha * prices[i] + (1 - alpha) * jma[i - 1]
    return jma
```

**Pattern:** EMA-like recursive calculation (simplified version of full Jurik algorithm)

---

#### TEMA (Triple Exponential Moving Average)
```python
@staticmethod
def tema(prices: np.ndarray, period: int = 14) -> np.ndarray:
    """Triple Exponential Moving Average"""
    ema1 = pd.Series(prices).ewm(span=period, adjust=False).mean().values
    ema2 = pd.Series(ema1).ewm(span=period, adjust=False).mean().values
    ema3 = pd.Series(ema2).ewm(span=period, adjust=False).mean().values
    return 3 * ema1 - 3 * ema2 + ema3
```

**Pattern:** Triple EMA smoothing: 3*EMA1 - 3*EMA2 + EMA3

---

#### KAMA (Kaufman Adaptive Moving Average)
```python
@staticmethod
def kama(prices: np.ndarray, period: int = 10, fast: int = 2, slow: int = 30) -> np.ndarray:
    """Kaufman Adaptive Moving Average"""
    change = np.abs(prices - np.roll(prices, period))
    volatility = pd.Series(np.abs(np.diff(prices, prepend=prices[0]))).rolling(period).sum().values

    er = np.zeros_like(prices)
    for i in range(period, len(prices)):
        if volatility[i] != 0:
            er[i] = change[i] / volatility[i]

    fastest = 2 / (fast + 1)
    slowest = 2 / (slow + 1)
    sc = (er * (fastest - slowest) + slowest) ** 2

    kama = np.zeros_like(prices)
    kama[0] = prices[0]
    for i in range(1, len(prices)):
        kama[i] = kama[i-1] + sc[i] * (prices[i] - kama[i-1])
    return kama
```

**Pattern:** Adaptive moving average with efficiency ratio (ER)

---

#### Hull MA
```python
@staticmethod
def hull_ma(prices: np.ndarray, period: int = 14) -> np.ndarray:
    """Hull Moving Average"""
    half_period = int(period / 2)
    sqrt_period = int(np.sqrt(period))

    wma_half = IndicatorLibrary._wma(prices, half_period)
    wma_full = IndicatorLibrary._wma(prices, period)

    raw_hma = 2 * wma_half - wma_full
    hma = IndicatorLibrary._wma(raw_hma, sqrt_period)
    return hma
```

**Pattern:** WMA(2*WMA(period/2) - WMA(period), sqrt(period))

---

### Momentum Indicators

#### RSI (Relative Strength Index)
```python
@staticmethod
def rsi(prices: np.ndarray, period: int = 14) -> np.ndarray:
    """Relative Strength Index"""
    delta = np.diff(prices, prepend=prices[0])
    gain = np.where(delta > 0, delta, 0)
    loss = np.where(delta < 0, -delta, 0)

    avg_gain = pd.Series(gain).rolling(window=period).mean().values
    avg_loss = pd.Series(loss).rolling(window=period).mean().values

    rs = avg_gain / (avg_loss + 1e-10)
    return 100 - (100 / (1 + rs))
```

**Pattern:** Standard RSI with small epsilon (1e-10) to avoid division by zero

---

#### Stochastic %K
```python
@staticmethod
def stochastic(high: np.ndarray, low: np.ndarray, close: np.ndarray, k_period: int = 14) -> np.ndarray:
    """Stochastic %K"""
    highest_high = pd.Series(high).rolling(window=k_period).max().values
    lowest_low = pd.Series(low).rolling(window=k_period).min().values

    numerator = (close - lowest_low) * 100
    denominator = highest_high - lowest_low

    stoch_k = np.full_like(close, 50.0, dtype=np.float64)
    mask = (denominator != 0) & (~np.isnan(denominator))
    stoch_k[mask] = numerator[mask] / denominator[mask]
    stoch_k[:k_period-1] = 0.0

    return stoch_k
```

**Pattern:** %K = ((Close - Lowest Low) / (Highest High - Lowest Low)) * 100

---

#### CCI (Commodity Channel Index)
```python
@staticmethod
def cci(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 20) -> np.ndarray:
    """Commodity Channel Index"""
    typical_price = (high + low + close) / 3
    sma = pd.Series(typical_price).rolling(window=period).mean().values

    cci = np.zeros(len(close))
    for i in range(period - 1, len(close)):
        mean_dev = np.mean(np.abs(typical_price[i - period + 1:i + 1] - sma[i]))
        if mean_dev != 0:
            cci[i] = (typical_price[i] - sma[i]) / (0.015 * mean_dev)
    return cci
```

**Pattern:** (Typical Price - SMA) / (0.015 * Mean Deviation)

---

### Volatility Indicators

#### ATR (Average True Range)
```python
@staticmethod
def atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
    """Average True Range"""
    tr1 = high - low
    tr2 = np.abs(high - np.roll(close, 1))
    tr3 = np.abs(low - np.roll(close, 1))
    tr = np.maximum(tr1, np.maximum(tr2, tr3))
    return pd.Series(tr).rolling(period).mean().values
```

**Pattern:** True Range = max(H-L, |H-Cp|, |L-Cp|), then SMA

---

#### Bollinger Bands Width
```python
@staticmethod
def bb_width(prices: np.ndarray, period: int = 20, std_dev: float = 2.0) -> np.ndarray:
    """Bollinger Bands Width"""
    sma = pd.Series(prices).rolling(period).mean().values
    std = pd.Series(prices).rolling(period).std().values
    upper = sma + (std_dev * std)
    lower = sma - (std_dev * std)
    return (upper - lower) / sma * 100
```

**Pattern:** (Upper - Lower) / Middle * 100 (normalized width)

---

### Volume Indicators

#### OBV (On Balance Volume)
```python
@staticmethod
def obv(close: np.ndarray, volume: np.ndarray) -> np.ndarray:
    """On Balance Volume"""
    direction = np.sign(np.diff(close, prepend=close[0]))
    return np.cumsum(direction * volume)
```

**Pattern:** Cumulative sum of (volume * price_direction)

---

#### MFI (Money Flow Index)
```python
@staticmethod
def mfi(high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray, period: int = 14) -> np.ndarray:
    """Money Flow Index"""
    typical_price = (high + low + close) / 3
    money_flow = typical_price * volume

    delta = np.diff(typical_price, prepend=typical_price[0])
    positive_flow = np.where(delta > 0, money_flow, 0)
    negative_flow = np.where(delta < 0, money_flow, 0)

    positive_mf = pd.Series(positive_flow).rolling(period).sum().values
    negative_mf = pd.Series(negative_flow).rolling(period).sum().values

    mfi = 100 - (100 / (1 + positive_mf / (negative_mf + 1e-10)))
    return mfi
```

**Pattern:** Volume-weighted RSI using typical price

---

## Numpy/Pandas Patterns

### Safe Division Pattern

```python
# ❌ WRONG - causes division by zero
result = numerator / denominator

# ✅ CORRECT - safe division
result = np.full_like(denominator, default_value, dtype=np.float64)
mask = (denominator != 0) & (~np.isnan(denominator))
result[mask] = numerator[mask] / denominator[mask]
```

### Array Shifting Pattern

```python
# Shift array by N periods (using roll wraps around)
prev_values = np.roll(prices, period)

# ⚠️ CAUTION: roll wraps around! Mask first N elements:
mask[:period] = False  # Exclude wrapped elements
```

### Element-wise Conditional Pattern

```python
# Where delta > 0, use delta; else use 0
gain = np.where(delta > 0, delta, 0)

# Complex conditions
mask = (denominator != 0) & (~np.isnan(denominator)) & (prices > 0)
result[mask] = calculation[mask]
```

### Rolling Window Pattern

```python
# Using pandas for rolling operations
sma = pd.Series(prices).rolling(window=period).mean().values
std = pd.Series(prices).rolling(window=period).std().values
maximum = pd.Series(high).rolling(window=period).max().values
```

### Exponential Smoothing Pattern

```python
# EMA with specified span
ema = pd.Series(prices).ewm(span=period, adjust=False).mean().values

# EMA with specified alpha
ema = pd.Series(prices).ewm(alpha=0.5, adjust=False).mean().values
```

### Array Initialization Pattern

```python
# Initialize zeros with same shape/dtype
result = np.zeros_like(prices)

# Initialize with default value
result = np.full_like(prices, 50.0, dtype=np.float64)

# Explicit dtype for float arrays
result = np.zeros(len(prices), dtype=np.float64)
```

---

## Testing Patterns

### Basic Test Structure

```python
import pytest
import numpy as np
from execution.indicators_library import IndicatorLibrary

def test_indicator():
    """Test indicator with sample data"""
    # Arrange
    prices = np.array([1, 2, 3, 4, 5, 4, 3, 2, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    period = 5

    # Act
    result = IndicatorLibrary.sma(prices, period)

    # Assert
    assert isinstance(result, np.ndarray)
    assert len(result) == len(prices)
    assert not np.isnan(result[period-1:])  # Values after warmup should be valid
```

### Validation Patterns

```python
# 1. Output type check
assert isinstance(result, np.ndarray)

# 2. Output shape check
assert result.shape == prices.shape

# 3. Warmup period handling
assert np.all(result[:period-1] == 0)  # Or check for specific warmup behavior

# 4. No NaN in valid range
assert not np.any(np.isnan(result[period-1:]))

# 5. Expected value comparison (with tolerance)
expected_last = 8.0
assert np.isclose(result[-1], expected_last, rtol=1e-5)
```

---

## Porting Guidelines

### When Porting MT5 Indicators to Python

#### 1. **MT5 Array indexing → Python numpy**

**MT5:**
```mql5
double close[];
ArraySetAsSeries(close, true);  // Reverse indexing
close[0] = current bar
```

**Python:**
```python
# Standard indexing (no reversal needed)
close[-1] = current bar  # Last element is most recent
close[0] = oldest bar     # First element is oldest
```

#### 2. **MT5 Loops → Vectorized numpy**

**MT5:**
```mql5
for(int i = 0; i < rates_total; i++) {
    buffer[i] = (close[i] + close[i-1]) / 2;
}
```

**Python:**
```python
# Vectorized calculation
buffer = (close + np.roll(close, 1)) / 2

# Or if you need a loop:
for i in range(1, len(close)):
    buffer[i] = (close[i] + close[i-1]) / 2
```

#### 3. **MT5 Indicator Buffers → numpy arrays**

**MT5:**
```mql5
SetIndexBuffer(0, buffer1);
SetIndexBuffer(1, buffer2);
```

**Python:**
```python
# Return tuple of arrays
def indicator(...):
    buffer1 = np.zeros_like(close)
    buffer2 = np.zeros_like(close)
    # ...
    return buffer1, buffer2
```

#### 4. **MT5 OnCalculate() → Static methods**

**MT5:**
```mql5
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
```

**Python:**
```python
@staticmethod
def indicator_name(high: np.ndarray, low: np.ndarray, close: np.ndarray,
                   volume: np.ndarray, period: int = 14) -> np.ndarray:
    """Indicator description"""
    # Implementation
    return result
```

### Common MT5 → Python Translations

| MT5 Function | Python Equivalent |
|--------------|-------------------|
| `ArraySetAsSeries(arr, true)` | Use reverse indexing: `arr[::-1]` |
| `ArrayGetAsSeries(arr)` | Check if array needs reversal |
| `ArraySize(arr)` | `len(arr)` |
| `ArrayResize(arr, size)` | `arr = np.resize(arr, size)` |
| `ArrayInitialize(arr, val)` | `arr[:] = val` or `arr.fill(val)` |
| `ArrayMaximum(arr, start, count)` | `np.max(arr[start:start+count])` |
| `ArrayMinimum(arr, start, count)` | `np.min(arr[start:start+count])` |
| `iMA(..., MODE_SMA, ...)` | `pd.Series(prices).rolling(period).mean()` |
| `iMA(..., MODE_EMA, ...)` | `pd.Series(prices).ewm(span=period).mean()` |
| `iATR(...)` | `IndicatorLibrary.atr(high, low, close, period)` |
| `iRSI(...)` | `IndicatorLibrary.rsi(prices, period)` |
| `iBands(...)` | Custom Bollinger Bands implementation |
| `iStochastic(...)` | `IndicatorLibrary.stochastic(high, low, close, k_period)` |
| `iCCI(...)` | `IndicatorLibrary.cci(high, low, close, period)` |
| `iMFI(...)` | `IndicatorLibrary.mfi(high, low, close, volume, period)` |
| `iOBV(...)` | `IndicatorLibrary.obv(close, volume)` |
| `MathMax(a, b)` | `np.maximum(a, b)` |
| `MathMin(a, b)` | `np.minimum(a, b)` |
| `MathAbs(x)` | `np.abs(x)` |
| `MathPow(x, y)` | `np.power(x, y)` or `x ** y` |
| `MathSqrt(x)` | `np.sqrt(x)` |
| `MathExp(x)` | `np.exp(x)` |
| `MathLog(x)` | `np.log(x)` |
| `MathFloor(x)` | `np.floor(x)` |
| `MathCeil(x)` | `np.ceil(x)` |
| `MathRound(x)` | `np.round(x)` |

---

## Summary

**Total Indicators:** 48 (13 trend + 12 momentum + 8 volatility + 16 oscillators/others)

**Key Patterns:**
1. **Pandas rolling operations** - For SMA, STD, MAX, MIN
2. **Pandas EWM** - For EMA and exponential smoothing
3. **Vectorized numpy** - For element-wise operations
4. **Safe division** - Always use masks to avoid division by zero
5. **OHLC operations** - Handle high/low/close arrays
6. **Stochastic calculations** - Normalize to 0-100 range

**Naming Conventions:**
- Methods: `lowercase_with_underscores`
- Parameters: `descriptive_names` (period, fast, slow, sigma, etc.)
- Return: Always `np.ndarray`

**Type Hints:**
- Input arrays: `np.ndarray`
- Period parameters: `int`
- Multiplier parameters: `float`
- Return type: `np.ndarray`

---

## References

- **Source File:** `execution/indicators_library.py`
- **Related Docs:** `docs/indicator_architecture_analysis.md`
- **Test Patterns:** `tests/test_indicators_baseline.py`
- **MT5 Reference:** MT5 Indicators in `MT5/Indicators/StonehillFOREX/UntestedMT5/`

---

**Generated:** 2026-02-02
**Maintainer:** MT5-AlgoLab DiscoveryEngine Team
**Version:** 1.0
