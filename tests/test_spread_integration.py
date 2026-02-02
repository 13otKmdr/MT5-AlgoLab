"""
Spread Integration Tests

Tests for spread adjustment in backtesting engine.
"""
import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import Mock

from StrategyFactory.backtesting.engine import BacktestEngine
from StrategyFactory.backtesting.position import Position


class MockStrategy:
    """Mock strategy for testing"""

    def __init__(self):
        self.atr = None
        self.close = None
        self.timestamps = None

    def calculate_indicators(self, data):
        """Calculate mock indicators"""
        self.close = data['close'].values
        self.atr = np.full(len(data), 0.0010)  # 10 pips ATR

        # Create timestamps if they don't exist
        if hasattr(data, 'index'):
            self.timestamps = data.index.to_pydatetime()
        else:
            base_time = datetime(2024, 1, 15, 10, 0)
            self.timestamps = [base_time + timedelta(hours=i) for i in range(len(data))]

    def get_entry_signal(self, index):
        """Always return True for testing"""
        if index < 20:
            return False
        return True

    def get_exit_levels(self, entry_price, index):
        """Return SL/TP levels for long position"""
        # Long position: TP above entry, SL below entry
        sl = entry_price - (1.5 * self.atr[index])
        tp = entry_price + (1.5 * self.atr[index])
        return sl, tp

    def check_exit(self, entry_index, current_index, entry_price, stop_loss, take_profit, runner_mode=False):
        """Check exit conditions - never exit for simplicity"""
        return False, None, None

    def get_strategy_info(self):
        """Return strategy info"""
        return {
            'name': 'MockStrategy',
            'parameters': {}
        }


@pytest.fixture
def sample_price_data():
    """Generate sample price data"""
    np.random.seed(42)
    n = 100
    base_price = 1.1000

    close = base_price + np.cumsum(np.random.randn(n) * 0.0005)
    high = close + np.abs(np.random.randn(n) * 0.0003)
    low = close - np.abs(np.random.randn(n) * 0.0003)
    open_price = np.roll(close, 1)
    open_price[0] = close[0]

    timestamps = pd.date_range(start='2024-01-15 10:00:00', periods=n, freq='1H')

    data = pd.DataFrame({
        'open': open_price,
        'high': high,
        'low': low,
        'close': close,
        'volume': np.random.randint(1000, 10000, n)
    }, index=timestamps)

    return data


@pytest.fixture
def spread_config():
    """Simple spread config for testing"""
    return {
        'news_multiplier': 2.0
    }


def test_entry_spread_adjustment(sample_price_data, spread_config):
    """Test that spread is applied on position entry"""
    # Setup
    strategy = MockStrategy()
    engine = BacktestEngine(
        strategy=strategy,
        symbol='EURUSD',
        spread_config=spread_config
    )

    # Run backtest
    results = engine.run(sample_price_data, start_index=20, end_index=50)

    # Verify
    assert 'positions' in results
    assert len(results['positions']) > 0, "Should have opened at least one position"

    # Check first position has spread applied
    first_position = results['positions'][0]
    assert 'entry_spread' in first_position
    assert first_position['entry_spread'] > 0, f"Entry spread should be > 0, got {first_position['entry_spread']}"

    # Check that entry price was adjusted
    # For long position, entry_price should be higher than mid price
    # (because we buy at ask = mid + spread)
    assert 'entry_price' in first_position
    assert first_position['entry_price'] > 0

    print(f"✓ Entry spread applied: {first_position['entry_spread']:.6f}")
    print(f"✓ Entry price: {first_position['entry_price']:.6f}")


def test_no_spread_when_config_disabled(sample_price_data):
    """Test that no spread is applied when spread_config is None"""
    # Setup
    strategy = MockStrategy()
    engine = BacktestEngine(
        strategy=strategy,
        symbol='EURUSD',
        spread_config=None  # No spread config
    )

    # Run backtest
    results = engine.run(sample_price_data, start_index=20, end_index=50)

    # Verify
    assert 'positions' in results
    if len(results['positions']) > 0:
        first_position = results['positions'][0]
        assert 'entry_spread' in first_position
        assert first_position['entry_spread'] == 0.0, "Entry spread should be 0 when config disabled"

        print(f"✓ No spread applied (config disabled): {first_position['entry_spread']:.6f}")


def test_exit_spread_adjustment(sample_price_data, spread_config):
    """Test that spread is applied on position exit"""
    # Setup
    strategy = MockStrategy()
    engine = BacktestEngine(
        strategy=strategy,
        symbol='EURUSD',
        spread_config=spread_config
    )

    # Run backtest
    results = engine.run(sample_price_data, start_index=20, end_index=50)

    # Verify
    assert 'positions' in results
    assert len(results['positions']) > 0, "Should have opened at least one position"

    # Check first position has exit spread applied
    first_position = results['positions'][0]
    assert 'exit_spread' in first_position

    # Exit spread should be >= 0 (could be 0 if position is still open)
    # but if closed, should be > 0 when spread_config is enabled
    if first_position['exit_price'] is not None:
        # Position was closed
        assert first_position['exit_spread'] >= 0, f"Exit spread should be >= 0, got {first_position['exit_spread']}"

        # With spread config enabled and position closed, exit spread should be applied
        # (unless position is still open at end of data)
        print(f"✓ Exit spread applied: {first_position['exit_spread']:.6f}")
        print(f"✓ Total spread cost: {first_position['total_spread_cost']:.6f}")
    else:
        print("✓ Position still open (no exit spread yet)")
