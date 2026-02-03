"""
Code structure verification for subtask-4-2
Does not require imports - just checks code patterns
"""
import re
from pathlib import Path

def verify_entry_spread_implementation():
    """Verify entry spread adjustment by checking code structure"""
    print("\n" + "="*70)
    print("CODE STRUCTURE VERIFICATION: Entry Spread Adjustment")
    print("="*70 + "\n")

    engine_path = Path(__file__).parent.parent / "StrategyFactory" / "backtesting" / "engine.py"

    if not engine_path.exists():
        print(f"✗ FAILED: engine.py not found at {engine_path}")
        return False

    with open(engine_path, 'r') as f:
        source = f.read()

    checks = []

    # Check 1: SpreadCalculator import
    print("Check 1: SpreadCalculator import...")
    if 'from .spread_calculator import SpreadCalculator' in source or \
       'from StrategyFactory.backtesting.spread_calculator import SpreadCalculator' in source:
        print("✓ PASSED: SpreadCalculator imported")
        checks.append(True)
    else:
        print("✗ FAILED: SpreadCalculator not imported")
        checks.append(False)

    # Check 2: symbol parameter in __init__
    print("\nCheck 2: symbol parameter in __init__...")
    # Look for symbol parameter in __init__ signature (may span multiple lines)
    init_match = re.search(r'def __init__\(.*?\):', source, re.DOTALL)
    if init_match and 'symbol' in init_match.group(0):
        print("✓ PASSED: symbol parameter added to __init__")
        checks.append(True)
    else:
        print("✗ FAILED: symbol parameter not found")
        checks.append(False)

    # Check 3: self.symbol assignment
    print("\nCheck 3: self.symbol assignment...")
    if 'self.symbol = symbol' in source:
        print("✓ PASSED: self.symbol assigned")
        checks.append(True)
    else:
        print("✗ FAILED: self.symbol not assigned")
        checks.append(False)

    # Check 4: spread_calculator initialization
    print("\nCheck 4: spread_calculator initialization...")
    if 'self.spread_calculator = None' in source and \
       'self.spread_calculator = SpreadCalculator(' in source:
        print("✓ PASSED: spread_calculator initialized conditionally")
        checks.append(True)
    else:
        print("✗ FAILED: spread_calculator not properly initialized")
        checks.append(False)

    # Check 5: Entry logic gets timestamp
    print("\nCheck 5: Entry logic gets timestamp...")
    if 'if hasattr(data.index, \'to_pydatetime\')' in source or \
       'if hasattr(data.index, "to_pydatetime")' in source:
        print("✓ PASSED: Timestamp extraction logic present")
        checks.append(True)
    else:
        print("✗ FAILED: Timestamp extraction not found")
        checks.append(False)

    # Check 6: Direction determination
    print("\nCheck 6: Direction determination from TP/SL...")
    if 'direction = \'long\' if take_profit > raw_entry_price' in source or \
       'direction = "long" if take_profit > raw_entry_price' in source:
        print("✓ PASSED: Direction determined from TP vs entry_price")
        checks.append(True)
    else:
        print("✗ FAILED: Direction determination not found")
        checks.append(False)

    # Check 7: adjust_entry_price call
    print("\nCheck 7: adjust_entry_price call...")
    if 'self.spread_calculator.adjust_entry_price(' in source:
        print("✓ PASSED: adjust_entry_price called")
        checks.append(True)
    else:
        print("✗ FAILED: adjust_entry_price not called")
        checks.append(False)

    # Check 8: adjusted_entry_price variable
    print("\nCheck 8: adjusted_entry_price variable...")
    if 'adjusted_entry_price' in source:
        print("✓ PASSED: adjusted_entry_price variable used")
        checks.append(True)
    else:
        print("✗ FAILED: adjusted_entry_price not found")
        checks.append(False)

    # Check 9: Position instantiation with entry_spread
    print("\nCheck 9: Position instantiation with entry_spread...")
    # Look for Position( with entry_spread parameter
    position_pattern = re.search(
        r'Position\(\s*[^)]*entry_spread\s*=',
        source,
        re.MULTILINE | re.DOTALL
    )
    if position_pattern:
        print("✓ PASSED: Position created with entry_spread parameter")
        checks.append(True)
    else:
        print("✗ FAILED: Position not created with entry_spread")
        checks.append(False)

    # Check 10: SL/TP recalculation based on adjusted price
    print("\nCheck 10: SL/TP recalculation with adjusted entry price...")
    if 'self.strategy.get_exit_levels(adjusted_entry_price' in source:
        print("✓ PASSED: SL/TP recalculated based on adjusted_entry_price")
        checks.append(True)
    else:
        print("✗ FAILED: SL/TP not recalculated")
        checks.append(False)

    # Summary
    print("\n" + "="*70)
    passed = sum(checks)
    total = len(checks)
    print(f"RESULTS: {passed}/{total} checks passed")
    print("="*70 + "\n")

    if all(checks):
        print("✓ ALL CHECKS PASSED!")
        print("\nImplementation summary:")
        print("  - SpreadCalculator imported and ready for use")
        print("  - BacktestEngine accepts symbol parameter")
        print("  - spread_calculator initialized when config provided")
        print("  - Entry price adjusted for spread on position open")
        print("  - Direction determined from take_profit vs entry_price")
        print("  - SL/TP recalculated based on adjusted entry price")
        print("  - Position tracks entry_spread cost")
        return True
    else:
        print("✗ SOME CHECKS FAILED")
        return False


if __name__ == '__main__':
    import sys
    try:
        success = verify_entry_spread_implementation()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
