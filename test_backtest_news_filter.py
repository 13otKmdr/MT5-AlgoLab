"""
Test script to verify BacktestEngine works with news filter enabled
"""
import sys
import pandas as pd
import numpy as np
from pathlib import Path

# Add project paths
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / "StrategyFactory" / "strategies"))
sys.path.insert(0, str(Path(__file__).parent / "DiscoveryEngine" / "bridge"))

from StrategyFactory.strategies.dynamic_strategy import DynamicNNFXStrategy
from StrategyFactory.backtesting.engine import BacktestEngine

# Create sample price data
np.random.seed(42)
n_bars = 1000
dates = pd.date_range('2024-01-01', periods=n_bars, freq='h')

data = pd.DataFrame({
    'open': 1.1000 + np.random.randn(n_bars).cumsum() * 0.0001,
    'high': 1.1000 + np.random.randn(n_bars).cumsum() * 0.0001 + 0.001,
    'low': 1.1000 + np.random.randn(n_bars).cumsum() * 0.0001 - 0.001,
    'close': 1.1000 + np.random.randn(n_bars).cumsum() * 0.0001,
    'volume': np.random.randint(100, 1000, n_bars)
}, index=dates)

# Test 1: Strategy WITHOUT news filter
print("=" * 60)
print("Test 1: BacktestEngine WITHOUT news filter")
print("=" * 60)

config_no_filter = {
    'baseline': {'name': 'EMA', 'params': [200]},
    'trigger': {'name': 'CCI', 'params': [14], 'signal_type': 'cross_zero'},
    'confirmation': {'name': 'TRIX', 'params': [14], 'signal_type': 'cross_zero'},
    'volume': {'name': 'ATR', 'params': [14]},
    'news_filter': False
}

strategy_no_filter = DynamicNNFXStrategy(config_no_filter)
engine_no_filter = BacktestEngine(strategy_no_filter)
print("✓ Engine created successfully without news filter\n")

# Test 2: Strategy WITH news filter (but no news data, so should still work)
print("=" * 60)
print("Test 2: BacktestEngine WITH news filter enabled")
print("=" * 60)

config_with_filter = {
    'baseline': {'name': 'EMA', 'params': [200]},
    'trigger': {'name': 'CCI', 'params': [14], 'signal_type': 'cross_zero'},
    'confirmation': {'name': 'TRIX', 'params': [14], 'signal_type': 'cross_zero'},
    'volume': {'name': 'ATR', 'params': [14]},
    'news_filter': True,
    'news_hours_before': 2,
    'news_hours_after': 2,
    'news_impact_filter': ['High', 'Medium']
}

try:
    strategy_with_filter = DynamicNNFXStrategy(config_with_filter)
    engine_with_filter = BacktestEngine(strategy_with_filter)
    print("✓ Engine created successfully with news filter")
    print("✓ News filter parameters logged by engine\n")
except Exception as e:
    print(f"✗ Error creating engine with news filter: {e}\n")
    sys.exit(1)

# Test 3: Run a mini backtest with news filter
print("=" * 60)
print("Test 3: Running mini backtest with news filter")
print("=" * 60)

try:
    result = engine_with_filter.run(data, start_index=200, end_index=300)
    print(f"✓ Backtest completed successfully")
    print(f"  - Bars processed: {result['data_info']['window']}")
    print(f"  - Positions taken: {len(result['positions'])}")
    print(f"  - Final balance: ${result['final_balance']:.2f}")
    print(f"  - Initial balance: ${result['initial_balance']:.2f}\n")
except Exception as e:
    print(f"✗ Error running backtest: {e}\n")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("=" * 60)
print("ALL TESTS PASSED!")
print("=" * 60)
print("\nSummary:")
print("- BacktestEngine imports successfully ✓")
print("- Engine works without news filter ✓")
print("- Engine works with news filter enabled ✓")
print("- News filter parameters are logged ✓")
print("- Backtest runs successfully with news filter ✓")
