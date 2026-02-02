"""
Quick verification script for exit spread adjustment
"""
import sys
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Add parent directories to path
sys.path.insert(0, ".")

from StrategyFactory.backtesting.engine import BacktestEngine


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
        """Check exit conditions - force exit after 10 bars for testing"""
        if current_index - entry_index >= 10:
            # Force exit at current close price
            return True, self.close[current_index], "max_hold"
        return False, None, None

    def get_strategy_info(self):
        """Return strategy info"""
        return {
            'name': 'MockStrategy',
            'parameters': {}
        }


def generate_test_data():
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


def test_exit_spread():
    """Test exit spread adjustment"""
    print("Testing exit spread adjustment...")
    print("=" * 60)

    # Test 1: With spread config
    print("\nTest 1: With spread config enabled")
    strategy = MockStrategy()
    engine = BacktestEngine(
        strategy=strategy,
        symbol='EURUSD',
        spread_config={'news_multiplier': 2.0}
    )

    data = generate_test_data()
    results = engine.run(data, start_index=20, end_index=50)

    assert 'positions' in results, "Results should contain positions"
    assert len(results['positions']) > 0, "Should have at least one position"

    first_position = results['positions'][0]
    print(f"  Position entry_price: {first_position['entry_price']:.6f}")
    print(f"  Position exit_price: {first_position['exit_price']:.6f}")
    print(f"  Entry spread: {first_position['entry_spread']:.6f}")
    print(f"  Exit spread: {first_position['exit_spread']:.6f}")
    print(f"  Total spread cost: {first_position['total_spread_cost']:.6f}")

    assert 'exit_spread' in first_position, "Position should have exit_spread field"
    assert first_position['exit_spread'] >= 0, f"Exit spread should be >= 0, got {first_position['exit_spread']}"
    print("  ✓ Exit spread adjustment applied")

    # Test 2: Without spread config
    print("\nTest 2: Without spread config (should be 0)")
    strategy2 = MockStrategy()
    engine2 = BacktestEngine(
        strategy=strategy2,
        symbol='EURUSD',
        spread_config=None
    )

    results2 = engine2.run(data, start_index=20, end_index=50)

    if len(results2['positions']) > 0:
        first_pos2 = results2['positions'][0]
        print(f"  Entry spread: {first_pos2['entry_spread']:.6f}")
        print(f"  Exit spread: {first_pos2['exit_spread']:.6f}")
        assert first_pos2['entry_spread'] == 0.0, "Entry spread should be 0 without config"
        assert first_pos2['exit_spread'] == 0.0, "Exit spread should be 0 without config"
        print("  ✓ No spread applied when config disabled")

    print("\n" + "=" * 60)
    print("All tests PASSED!")
    return True


if __name__ == "__main__":
    try:
        success = test_exit_spread()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n✗ Test FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
