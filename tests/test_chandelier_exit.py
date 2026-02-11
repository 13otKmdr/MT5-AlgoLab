import numpy as np
import pytest
from DiscoveryEngine.indicators.baseline.chandelier_exit import ChandelierExit

class TestChandelierExit:
    def test_basic_calculation(self):
        """Test basic calculation without shift."""
        # Simple uptrend then downtrend
        high = np.array([10, 11, 12, 13, 12, 11, 10, 9, 8, 7], dtype=float)
        low = np.array([ 9, 10, 11, 12, 11, 10,  9, 8, 7, 6], dtype=float)
        close = np.array([9.5, 10.5, 11.5, 12.5, 11.5, 10.5, 9.5, 8.5, 7.5, 6.5], dtype=float)
        open_p = close # not used
        volume = np.zeros_like(close)

        indicator = ChandelierExit()
        result = indicator.calculate(open_p, high, low, close, volume,
                                   range_period=3, atr_period=3, atr_multiplier=2.0, shift=0)

        assert len(result) == len(close)
        assert np.isnan(result[0]) # Not enough data
        # Check that we have values eventually
        assert not np.isnan(result[-1])

    def test_shift_handling(self):
        """Test calculation with shift."""
        high = np.array([10, 11, 12, 13, 14, 15, 16, 17, 18, 19], dtype=float)
        low = np.array([ 9, 10, 11, 12, 13, 14, 15, 16, 17, 18], dtype=float)
        close = (high + low) / 2

        indicator = ChandelierExit()
        # With shift=1, the ATR used is from previous bar
        result_shift = indicator.calculate(close, high, low, close, None,
                                         range_period=3, atr_period=3, atr_multiplier=2.0, shift=1)

        # With shift=0
        result_no_shift = indicator.calculate(close, high, low, close, None,
                                            range_period=3, atr_period=3, atr_multiplier=2.0, shift=0)

        # They should differ
        assert not np.allclose(result_shift[5:], result_no_shift[5:], equal_nan=True)

    def test_empty_input(self):
        indicator = ChandelierExit()
        res = indicator.calculate([], [], [], [], [])
        assert len(res) == 0

    def test_insufficient_input(self):
        indicator = ChandelierExit()
        close = np.array([1, 2, 3])
        res = indicator.calculate(close, close, close, close, close, range_period=5)
        assert np.all(np.isnan(res))
