"""
Verification script for entry spread adjustment (subtask-4-2)
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def verify_implementation():
    """Verify that spread adjustment is implemented correctly"""
    print("\n" + "="*70)
    print("VERIFICATION: Entry Spread Adjustment (subtask-4-2)")
    print("="*70 + "\n")

    # Check 1: Verify SpreadCalculator import
    print("Check 1: Verify SpreadCalculator import in engine.py...")
    try:
        from StrategyFactory.backtesting import engine
        assert hasattr(engine, 'SpreadCalculator'), "SpreadCalculator not imported"
        print("✓ PASSED: SpreadCalculator imported")
    except Exception as e:
        print(f"✗ FAILED: {e}")
        return False

    # Check 2: Verify BacktestEngine.__init__ has symbol parameter
    print("\nCheck 2: Verify BacktestEngine.__init__ has symbol parameter...")
    try:
        from StrategyFactory.backtesting.engine import BacktestEngine
        import inspect
        sig = inspect.signature(BacktestEngine.__init__)
        params = list(sig.parameters.keys())
        assert 'symbol' in params, "symbol parameter not found in __init__"
        assert 'spread_config' in params, "spread_config parameter not found in __init__"
        print(f"✓ PASSED: __init__ has symbol and spread_config parameters")
        print(f"  Parameters: {params}")
    except Exception as e:
        print(f"✗ FAILED: {e}")
        return False

    # Check 3: Verify spread_calculator is initialized
    print("\nCheck 3: Verify spread_calculator initialization...")
    try:
        from StrategyFactory.backtesting.engine import BacktestEngine
        from StrategyFactory.strategies.trix_aroon_ema import TrixAroonEmaStrategy

        strategy = TrixAroonEmaStrategy()
        spread_config = {'news_multiplier': 2.0}
        engine = BacktestEngine(strategy, symbol='EURUSD', spread_config=spread_config)

        assert hasattr(engine, 'spread_calculator'), "spread_calculator attribute not found"
        assert engine.spread_calculator is not None, "spread_calculator should not be None when config provided"
        assert hasattr(engine, 'symbol'), "symbol attribute not found"
        assert engine.symbol == 'EURUSD', f"symbol should be 'EURUSD', got {engine.symbol}"
        print("✓ PASSED: spread_calculator initialized correctly")
        print(f"  Calculator type: {type(engine.spread_calculator).__name__}")
        print(f"  Symbol: {engine.symbol}")
    except Exception as e:
        print(f"✗ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

    # Check 4: Verify spread_calculator is None when config not provided
    print("\nCheck 4: Verify spread_calculator is None when config not provided...")
    try:
        from StrategyFactory.backtesting.engine import BacktestEngine
        from StrategyFactory.strategies.trix_aroon_ema import TrixAroonEmaStrategy

        strategy = TrixAroonEmaStrategy()
        engine = BacktestEngine(strategy, spread_config=None)

        assert hasattr(engine, 'spread_calculator'), "spread_calculator attribute not found"
        assert engine.spread_calculator is None, "spread_calculator should be None when config not provided"
        print("✓ PASSED: spread_calculator is None when config not provided")
    except Exception as e:
        print(f"✗ FAILED: {e}")
        return False

    # Check 5: Verify entry logic calls adjust_entry_price
    print("\nCheck 5: Verify entry logic uses spread calculator...")
    try:
        # Read the engine.py source and check for spread adjustment logic
        engine_path = project_root / "StrategyFactory" / "backtesting" / "engine.py"
        with open(engine_path, 'r') as f:
            source = f.read()

        # Check for key patterns
        patterns_to_check = [
            ('spread_calculator.adjust_entry_price', 'Calls adjust_entry_price'),
            ('entry_spread', 'Tracks entry_spread'),
            ('adjusted_entry_price', 'Uses adjusted entry price'),
            ('direction = \'long\' if take_profit > raw_entry_price', 'Determines direction from TP'),
        ]

        all_found = True
        for pattern, description in patterns_to_check:
            if pattern in source:
                print(f"  ✓ Found: {description}")
            else:
                print(f"  ✗ Missing: {description} (pattern: {pattern})")
                all_found = False

        if all_found:
            print("✓ PASSED: Entry logic includes spread adjustment")
        else:
            print("✗ FAILED: Some patterns missing in entry logic")
            return False
    except Exception as e:
        print(f"✗ FAILED: {e}")
        return False

    # Check 6: Verify Position gets entry_spread parameter
    print("\nCheck 6: Verify Position constructor receives entry_spread...")
    try:
        engine_path = project_root / "StrategyFactory" / "backtesting" / "engine.py"
        with open(engine_path, 'r') as f:
            source = f.read()

        # Look for Position instantiation with entry_spread
        if 'Position(' in source and 'entry_spread=' in source:
            print("✓ PASSED: Position instantiated with entry_spread parameter")
        else:
            print("✗ FAILED: Position not instantiated with entry_spread")
            return False
    except Exception as e:
        print(f"✗ FAILED: {e}")
        return False

    print("\n" + "="*70)
    print("ALL VERIFICATION CHECKS PASSED!")
    print("="*70 + "\n")
    return True


if __name__ == '__main__':
    try:
        success = verify_implementation()
        if success:
            print("\n✓ Entry spread adjustment successfully implemented!")
            print("  - SpreadCalculator imported and initialized")
            print("  - Symbol parameter added to BacktestEngine")
            print("  - Entry price adjusted for spread on position open")
            print("  - Position tracks entry_spread cost")
            sys.exit(0)
        else:
            print("\n✗ Verification failed")
            sys.exit(1)
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
