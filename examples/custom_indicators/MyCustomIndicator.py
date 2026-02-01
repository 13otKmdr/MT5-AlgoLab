"""
Example Custom Indicator
This file demonstrates how to create a custom indicator for the MT5-AlgoLab system.
Users can copy this file as a template for their own indicators.
"""
import sys
from pathlib import Path
from abc import ABC, abstractmethod

# Add user site-packages to path for standalone validation
if __name__ == "__main__":
    user_site = Path.home() / "AppData" / "Roaming" / "Python" / "Python311" / "site-packages"
    if user_site.exists():
        sys.path.insert(0, str(user_site))

import numpy as np
import pandas as pd

# Add project root to path for template validation
if __name__ == "__main__":
    project_root = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(project_root))
    # Try importing from project, fall back to standalone definition
    try:
        from DiscoveryEngine.indicators.base import BaseIndicator
    except ImportError:
        # Standalone BaseIndicator definition for validation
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


class MyCustomIndicator(BaseIndicator):
    """
    A simple custom indicator that calculates a momentum value based on
    price change over a specified period.

    This is provided as an example/template for users to create their own indicators.
    """

    @property
    def name(self):
        return "MYCUSTOM"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        """
        Calculate custom momentum indicator.

        Args:
            open_p: Open prices array
            high: High prices array
            low: Low prices array
            close: Close prices array
            volume: Volume array
            period: Lookback period (default: 14)
            **kwargs: Additional parameters

        Returns:
            numpy array: Indicator values
        """
        # Calculate price change
        price_change = np.diff(close, prepend=close[0])

        # Calculate simple moving average of price change
        if len(close) < period:
            # Not enough data, return zeros
            return np.zeros_like(close)

        # Use rolling mean for momentum calculation
        momentum = np.zeros_like(close)
        for i in range(period, len(close)):
            momentum[i] = np.mean(price_change[i-period+1:i+1])

        return momentum


def validate_indicator():
    """
    Validate the MyCustomIndicator implementation.

    This function checks that the MyCustomIndicator class properly
    implements all required methods and properties.
    """
    print("Validating MyCustomIndicator...")

    try:
        # Create instance
        indicator = MyCustomIndicator()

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

        print("✓ MyCustomIndicator validation passed")
        print(f"  Indicator Name: {indicator.name}")
        print(f"  Indicator Type: {indicator.type}")
        print(f"  Sample Output Shape: {result.shape}")
        print("\nMyCustomIndicator is ready to use!")

        return True

    except AssertionError as e:
        print(f"✗ MyCustomIndicator validation failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False


if __name__ == "__main__":
    """
    Run validation when executed directly.
    """
    success = validate_indicator()
    exit(0 if success else 1)
