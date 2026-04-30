import numpy as np
from DiscoveryEngine.indicators.baseline.turtle_trading_channel import TurtleTradingChannel

class TestTurtleTradingChannel:
    def setup_method(self):
        self.indicator = TurtleTradingChannel()
        # Create some predictable test data
        self.close = np.array([10, 11, 12, 11, 10, 9, 8, 9, 10, 11, 12, 13, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 6, 7, 8, 9, 10])
        self.high = self.close + 1
        self.low = self.close - 1
        self.open_p = self.close
        self.volume = np.ones_like(self.close)

    def test_turtle_trading_channel_basic(self):
        result = self.indicator.calculate(
            self.open_p, self.high, self.low, self.close, self.volume,
            trade_period=5, stop_period=3
        )
        assert len(result) == len(self.close)
        assert not np.isnan(result[-1])

    def test_turtle_trading_channel_bands(self):
        result = self.indicator.calculate(
            self.open_p, self.high, self.low, self.close, self.volume,
            trade_period=5, stop_period=3, calc_bands=True
        )
        assert len(result) == 5
        for band in result:
            assert len(band) == len(self.close)

    def test_turtle_trading_channel_empty(self):
        result = self.indicator.calculate(
            np.array([]), np.array([]), np.array([]), np.array([]), np.array([]),
            trade_period=5, stop_period=3
        )
        assert len(result) == 0

    def test_turtle_trading_channel_insufficient_data(self):
        result = self.indicator.calculate(
            self.open_p[:3], self.high[:3], self.low[:3], self.close[:3], self.volume[:3],
            trade_period=5, stop_period=3
        )
        assert len(result) == 3
        assert np.all(np.isnan(result))
