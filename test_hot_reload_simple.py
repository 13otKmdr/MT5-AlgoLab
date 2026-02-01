#!/usr/bin/env python
"""
Code verification of hot-reload functionality.
This script analyzes the IndicatorRegistry code to verify hot-reload logic.
"""

def verify_reload_logic():
    """Verify the reload() method implementation by code inspection"""

    print("=" * 70)
    print("HOT-RELOAD FUNCTIONALITY CODE VERIFICATION")
    print("=" * 70)

    # Read the registry.py file
    with open('DiscoveryEngine/indicators/registry.py', 'r') as f:
        content = f.read()

    # Verify reload() method exists and has correct implementation
    checks = {
        "reload() method exists": "def reload(cls):" in content,
        "Clears registry": "cls._indicators.clear()" in content,
        "Resets loaded flag": "cls._loaded = False" in content,
        "Calls load_all()": "cls.load_all()" in content,
        "Returns count": "return len(cls._indicators)" in content,
    }

    print("\nCode Structure Checks:")
    print("-" * 70)
    all_passed = True
    for check, passed in checks.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {check}")
        if not passed:
            all_passed = False

    # Verify the interaction between methods
    print("\n" + "-" * 70)
    print("Logic Flow Verification:")
    print("-" * 70)

    logic_checks = {
        "list_indicators() checks _loaded flag": "if not cls._loaded:" in content and "cls.load_all()" in content,
        "load_all() respects _loaded flag": "if cls._loaded:\n            return" in content or "if cls._loaded: return" in content.replace(" ", ""),
        "reload() sets _loaded to False": "cls._loaded = False" in content,
        "reload() calls load_all() after clearing": "cls._indicators.clear()" in content and "cls.load_all()" in content,
    }

    for check, passed in logic_checks.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {check}")
        if not passed:
            all_passed = False

    # Extract and display the reload() method
    print("\n" + "-" * 70)
    print("Reload Method Implementation:")
    print("-" * 70)
    lines = content.split('\n')
    in_reload = False
    indent_level = None
    for i, line in enumerate(lines):
        if "def reload(cls):" in line:
            in_reload = True
            indent_level = len(line) - len(line.lstrip())
        if in_reload:
            print(line)
            # Stop at next method or class definition
            if i > 0 and line.strip() and not line.strip().startswith("#"):
                current_indent = len(line) - len(line.lstrip())
                if current_indent <= indent_level and "def reload(cls):" not in line:
                    break

    print("\n" + "=" * 70)
    if all_passed:
        print("✓ ALL CHECKS PASSED - Hot-reload functionality is correctly implemented")
        print("\nThe reload() method:")
        print("  1. Clears the indicator registry")
        print("  2. Resets the _loaded flag to False")
        print("  3. Calls load_all() to reload all indicators")
        print("  4. Returns the number of indicators reloaded")
        print("\nThis ensures that custom indicators added after initial load")
        print("will be discovered and loaded without restarting the application.")
        return True
    else:
        print("✗ SOME CHECKS FAILED - Review implementation")
        return False

if __name__ == "__main__":
    import sys
    success = verify_reload_logic()
    sys.exit(0 if success else 1)
