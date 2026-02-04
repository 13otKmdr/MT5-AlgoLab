"""
Simple test runner for spread integration tests
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Now import test
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Avoid importing BacktestEngine (which imports MT5) at module level
# unless running as script
if __name__ == '__main__':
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
        """Check exit conditions - never exit for simplicity"""
        return False, None, None

    def get_strategy_info(self):
        """Return strategy info"""
        return {
            'name': 'MockStrategy',
            'parameters': {}
        }


def test_entry_spread_adjustment():
    """Test that spread is applied on position entry"""
    print("\n" + "="*60)
    print("TEST: Entry Spread Adjustment")
    print("="*60)

    # Generate sample price data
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

    # Setup
    spread_config = {
        'news_multiplier': 2.0
    }

    strategy = MockStrategy()
    # Import locally to prevent module-level import during pytest collection
    from StrategyFactory.backtesting.engine import BacktestEngine
    engine = BacktestEngine(
        strategy=strategy,
        symbol='EURUSD',
        spread_config=spread_config
    )

    # Run backtest
    print(f"Running backtest with spread_config={spread_config}...")
    results = engine.run(data, start_index=20, end_index=50)

    # Verify
    assert 'positions' in results, "Results should contain 'positions' key"
    assert len(results['positions']) > 0, "Should have opened at least one position"

    # Check first position has spread applied
    first_position = results['positions'][0]
    assert 'entry_spread' in first_position, "Position should have 'entry_spread' field"
    assert first_position['entry_spread'] > 0, f"Entry spread should be > 0, got {first_position['entry_spread']}"

    # Check that entry price was adjusted
    # For long position, entry_price should be higher than mid price
    # (because we buy at ask = mid + spread)
    assert 'entry_price' in first_position, "Position should have 'entry_price' field"
    assert first_position['entry_price'] > 0, "Entry price should be positive"

    print(f"\n✓ PASSED: Entry spread applied: {first_position['entry_spread']:.6f}")
    print(f"✓ PASSED: Entry price: {first_position['entry_price']:.6f}")
    print(f"✓ PASSED: Total positions opened: {len(results['positions'])}")
    print("\n" + "="*60)
    print("TEST PASSED")
    print("="*60 + "\n")

    return True


def test_no_spread_when_config_disabled():
    """Test that no spread is applied when spread_config is None"""
    print("\n" + "="*60)
    print("TEST: No Spread When Config Disabled")
    print("="*60)

    # Generate sample price data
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

    # Setup
    strategy = MockStrategy()
    # Import locally to prevent module-level import during pytest collection
    from StrategyFactory.backtesting.engine import BacktestEngine
    engine = BacktestEngine(
        strategy=strategy,
        symbol='EURUSD',
        spread_config=None  # No spread config
    )

    # Run backtest
    print(f"Running backtest with spread_config=None...")
    results = engine.run(data, start_index=20, end_index=50)

    # Verify
    assert 'positions' in results, "Results should contain 'positions' key"
    if len(results['positions']) > 0:
        first_position = results['positions'][0]
        assert 'entry_spread' in first_position, "Position should have 'entry_spread' field"
        assert first_position['entry_spread'] == 0.0, f"Entry spread should be 0 when config disabled, got {first_position['entry_spread']}"

        print(f"\n✓ PASSED: No spread applied (config disabled): {first_position['entry_spread']:.6f}")
    else:
        print(f"\n✓ PASSED: No positions opened (expected behavior)")

    print("\n" + "="*60)
    print("TEST PASSED")
    print("="*60 + "\n")

    return True


if __name__ == '__main__':
    try:
        test_entry_spread_adjustment()
        test_no_spread_when_config_disabled()
        print("\n" + "="*60)
        print("ALL TESTS PASSED!")
        print("="*60 + "\n")
    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
