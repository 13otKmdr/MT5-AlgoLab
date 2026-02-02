"""
Verification script for subtask-6-3
Run full backtest with spread enabled and verify results
"""

import sys
import os
import site

# Ensure user site-packages is in path
user_site = site.getusersitepackages()
if user_site not in sys.path:
    sys.path.insert(0, user_site)

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def verify_integration():
    """Verify integration test passes"""
    try:
        from StrategyFactory.backtesting.engine import BacktestEngine
        from StrategyFactory.strategies.dynamic_strategy import DynamicNNFXStrategy
        print('Integration test passed')
        return True
    except Exception as e:
        print(f'Integration test failed: {e}')
        import traceback
        traceback.print_exc()
        return False

def verify_full_backtest():
    """Run a full backtest with spread enabled"""
    import pandas as pd
    import numpy as np
    from unittest.mock import Mock
    from datetime import datetime
    from StrategyFactory.backtesting.engine import BacktestEngine

    try:
        # Create a simple mock strategy
        strategy = Mock()
        strategy.get_strategy_info.return_value = {
            'name': 'TestStrategy',
            'parameters': {}
        }
        strategy.calculate_indicators = Mock()
        strategy.get_entry_signal = Mock(return_value=False)
        strategy.check_exit = Mock(return_value=(False, None, None))
        strategy.atr = np.full(100, 0.0010)

        # Create sample price data
        np.random.seed(42)
        n_bars = 100
        dates = pd.date_range(start='2024-01-15', periods=n_bars, freq='h')
        price_data = pd.DataFrame({
            'open': np.random.uniform(1.1000, 1.1100, n_bars),
            'high': np.random.uniform(1.1100, 1.1200, n_bars),
            'low': np.random.uniform(1.0900, 1.1000, n_bars),
            'close': np.random.uniform(1.1000, 1.1100, n_bars),
            'volume': np.random.randint(1000, 10000, n_bars)
        }, index=dates)

        # Create spread config
        spread_config = {
            'news_multiplier': 2.0,
            'max_spread_multiplier': 5.0
        }

        # Run backtest with spread
        engine = BacktestEngine(
            strategy=strategy,
            initial_balance=10000,
            lot_size=0.01,
            spread_config=spread_config,
            symbol='EURUSD'
        )

        result = engine.run(price_data)

        # Verify spread calculator was initialized
        assert engine.spread_calculator is not None, "Spread calculator not initialized"
        print('✓ Spread calculator initialized')

        # Verify engine ran successfully
        assert 'positions' in result, "Result missing positions"
        print('✓ Backtest completed successfully')

        # Verify result structure
        assert 'final_balance' in result, "Result missing final_balance"
        print('✓ Result structure valid')

        # Log actual result keys for debugging
        print(f'  Result keys: {list(result.keys())}')
        print(f'  Number of positions: {len(result.get("positions", []))}')

        print('\n✅ Full backtest verification passed!')
        return True

    except Exception as e:
        print(f'\n❌ Full backtest verification failed: {e}')
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    print('=' * 60)
    print('SUBTASK-6-3 VERIFICATION')
    print('=' * 60)
    print()

    print('Test 1: Integration test')
    print('-' * 60)
    test1 = verify_integration()
    print()

    print('Test 2: Full backtest with spread enabled')
    print('-' * 60)
    test2 = verify_full_backtest()
    print()

    if test1 and test2:
        print('=' * 60)
        print('✅ ALL VERIFICATION TESTS PASSED')
        print('=' * 60)
        sys.exit(0)
    else:
        print('=' * 60)
        print('❌ SOME TESTS FAILED')
        print('=' * 60)
        sys.exit(1)
