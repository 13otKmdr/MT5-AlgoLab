"""
Custom Indicator Template for MT5-AlgoLab
===========================================

This template provides a starting point for creating custom indicators
that can be automatically discovered by the MT5-AlgoLab Discovery Engine.

REQUIREMENTS:
1. Copy this file to ~/.mt5algolab/indicators/
2. Rename the file to match your indicator name (e.g., MyIndicator.py)
3. Replace 'CustomIndicator' with your class name
4. Implement the calculate() method with your logic
5. Your indicator will be auto-discovered on next discovery run

INDICATOR TYPES:
- trigger: Momentum indicators for entry signals (e.g., RSI, CCI)
- baseline: Trend filters (e.g., EMA, SMA)
- confirmation: Confirmation signals (e.g., MACD)
- volume: Volume/volatility filters (e.g., ATR)

EXAMPLE USAGE:
    # Create ~/.mt5algolab/indicators/MyIndicator.py
    from DiscoveryEngine.indicators.base import BaseIndicator
    import numpy as np
    import pandas as pd

    class MyIndicator(BaseIndicator):
        @property
        def name(self):
            return "MYINDICATOR"

        @property
        def type(self):
            return "trigger"

        def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
            # Your calculation logic here
            return result_array

VALIDATION:
Run this file directly to validate your implementation:
    python templates/custom_indicator_template.py
"""

import sys
from pathlib import Path
from abc import ABC, abstractmethod

# Add user site-packages to path for template validation
if __name__ == "__main__":
    user_site = Path.home() / "AppData" / "Roaming" / "Python" / "Python311" / "site-packages"
    if user_site.exists():
        sys.path.insert(0, str(user_site))

import numpy as np
import pandas as pd

# Add project root to path for template validation
if __name__ == "__main__":
    project_root = Path(__file__).parent.parent
    sys.path.insert(0, str(project_root))
    # Try importing from project, fall back to standalone definition
    try:
        from DiscoveryEngine.indicators.base import BaseIndicator
    except ImportError:
        # Standalone BaseIndicator definition for template validation
        class BaseIndicator(ABC):
            @property
            @abstractmethod
            def name(self) -> str:
                """Unique name of the indicator"""
                pass

            @property
            @abstractmethod
            def type(self) -> str:
                """Type: trend, momentum, volatility, or oscillator"""
                pass

            @abstractmethod
            def calculate(self, open_p: np.ndarray, high: np.ndarray, low: np.ndarray,
                         close: np.ndarray, volume: np.ndarray, **kwargs) -> np.ndarray:
                """Calculate the indicator"""
                pass
else:
    # When imported, use the real BaseIndicator
    from DiscoveryEngine.indicators.base import BaseIndicator


class CustomIndicator(BaseIndicator):
    """
    Custom Indicator Template

    Replace this class with your own implementation.

    REQUIRED PROPERTIES:
    - name: Unique identifier (uppercase, no spaces)
    - type: One of [trigger, baseline, confirmation, volume]

    REQUIRED METHOD:
    - calculate(): Compute indicator values from OHLCV data
    """

    @property
    def name(self):
        """
        Unique name of the indicator.

        Returns:
            str: Indicator name (uppercase, no spaces)

        Example:
            return "RSI"
            return "MY_CUSTOM_INDICATOR"
        """
        return "CUSTOM_INDICATOR"

    @property
    def type(self):
        """
        Type category of the indicator.

        Returns:
            str: One of [trigger, baseline, confirmation, volume]

        Categories:
            - trigger: Entry signals (momentum oscillators)
            - baseline: Trend filters (moving averages)
            - confirmation: Trend confirmation (MACD, etc.)
            - volume: Volume/volatility filters (ATR, etc.)
        """
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        """
        Calculate indicator values from OHLCV data.

        Args:
            open_p (np.ndarray): Open prices array
            high (np.ndarray): High prices array
            low (np.ndarray): Low prices array
            close (np.ndarray): Close prices array
            volume (np.ndarray): Volume array
            period (int): Calculation period (default: 14)
            **kwargs: Additional parameters (e.g., multiplier, std_dev)

        Returns:
            np.ndarray: Indicator values (same length as input arrays)

        IMPORTANT:
        - Return array MUST be same length as input arrays
        - Handle edge cases (insufficient data, division by zero)
        - Use vectorized operations for performance
        - Validate inputs are numpy arrays

        Example Implementation:
            # Simple Moving Average
            return pd.Series(close).rolling(window=period).mean().values

            # RSI-style calculation
            delta = np.diff(close, prepend=close[0])
            gain = np.where(delta > 0, delta, 0)
            loss = np.where(delta < 0, -delta, 0)
            avg_gain = pd.Series(gain).rolling(window=period).mean().values
            avg_loss = pd.Series(loss).rolling(window=period).mean().values
            rs = avg_gain / (avg_loss + 1e-10)
            return 100 - (100 / (1 + rs))
        """
        # Convert inputs to numpy arrays if needed
        close = np.asarray(close)
        high = np.asarray(high)
        low = np.asarray(low)

        # Initialize result array with zeros
        result = np.zeros(len(close))

        # Validate minimum data requirements
        if len(close) < period:
            return result

        # === REPLACE WITH YOUR CALCULATION LOGIC ===
        # Example: Simple Moving Average (remove and replace)
        sma = pd.Series(close).rolling(window=period).mean().values

        # Handle NaN values from rolling calculations
        sma = np.nan_to_num(sma, nan=0.0)

        return sma


def validate_template():
    """
    Validate the template implementation.

    This function checks that the CustomIndicator class properly
    implements all required methods and properties.
    """
    print("Validating Custom Indicator Template...")

    try:
        # Create instance
        indicator = CustomIndicator()

        # Check required properties
        assert hasattr(indicator, 'name'), "Missing 'name' property"
        assert hasattr(indicator, 'type'), "Missing 'type' property"
        assert hasattr(indicator, 'calculate'), "Missing 'calculate' method"

        # Check property types
        assert isinstance(indicator.name, str), "name must return str"
        assert isinstance(indicator.type, str), "type must return str"
        assert indicator.type in ['trigger', 'baseline', 'confirmation', 'volume'], \
            f"type must be one of [trigger, baseline, confirmation, volume], got: {indicator.type}"

        # Check calculate method signature
        import inspect
        sig = inspect.signature(indicator.calculate)
        params = list(sig.parameters.keys())
        required_params = ['open_p', 'high', 'low', 'close', 'volume']
        for param in required_params:
            assert param in params, f"calculate() missing parameter: {param}"

        # Test with sample data
        n = 100
        open_p = np.random.rand(n) * 100
        high = open_p + np.random.rand(n) * 5
        low = open_p - np.random.rand(n) * 5
        close = open_p + np.random.rand(n) * 2 - 1
        volume = np.random.rand(n) * 1000

        result = indicator.calculate(open_p, high, low, close, volume, period=14)

        # Validate output
        assert isinstance(result, np.ndarray), "calculate() must return np.ndarray"
        assert len(result) == len(close), \
            f"Output length {len(result)} != input length {len(close)}"

        print("✓ Template validation passed")
        print(f"  Indicator Name: {indicator.name}")
        print(f"  Indicator Type: {indicator.type}")
        print(f"  Sample Output Shape: {result.shape}")
        print("\nTemplate is ready to use!")
        print("Next steps:")
        print("  1. Copy this file to ~/.mt5algolab/indicators/")
        print("  2. Rename to match your indicator (e.g., MyIndicator.py)")
        print("  3. Replace 'CustomIndicator' class with your implementation")
        print("  4. Run discovery to test your indicator")

        return True

    except AssertionError as e:
        print(f"✗ Template validation failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False


if __name__ == "__main__":
    """
    Run validation when template is executed directly.
    """
    success = validate_template()
    exit(0 if success else 1)
