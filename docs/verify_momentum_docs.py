#!/usr/bin/env python3
"""
Verification script for momentum documentation.
Checks that momentum.rst is properly structured and integrated.
"""

import os
import sys
from pathlib import Path

def check_momentum_rst_exists():
    """Check that momentum.rst exists."""
    path = Path("momentum.rst")
    if not path.exists():
        print("❌ momentum.rst does not exist")
        return False
    print("✓ momentum.rst exists")
    return True

def check_momentum_in_toctree():
    """Check that momentum is in index.rst toctree."""
    with open("index.rst", "r") as f:
        content = f.read()
        if "momentum" not in content:
            print("❌ 'momentum' not found in index.rst")
            return False
        if "momentum" not in content.split(".. toctree::")[1].split("..")[0]:
            print("❌ 'momentum' not in toctree directive")
            return False
    print("✓ 'momentum' is in index.rst toctree")
    return True

def check_automodule_directive():
    """Check that momentum.rst has automodule directive."""
    with open("momentum.rst", "r") as f:
        content = f.read()
        if ".. automodule:: DiscoveryEngine.indicators.momentum" not in content:
            print("❌ automodule directive not found")
            return False
    print("✓ automodule directive present")
    return True

def check_indicator_list():
    """Check that all 16 indicators are listed."""
    expected_indicators = [
        'AnchoredMomentum',
        'Fibonacci_Channel',
        'Price_Momentum_Oscillator',
        'Squeeze_Momentum_Indicator',
        'Polychromatic_momentum___extended',
        'RecursiveMA',
        'Schaff_trend_cycle___nlma',
        'Schaff_trend_Jurik_volty_adaptive_RSX',
        'TTF',
        'Trendilo',
        'TrendLord',
        'Twiggs_Money_Flow',
        'Volatility_quality',
        'Vortex',
        'ZeroLagEMA',
        'Zero_lag_MA',
    ]

    with open("momentum.rst", "r") as f:
        content = f.read()

    missing = []
    for indicator in expected_indicators:
        if indicator not in content:
            missing.append(indicator)

    if missing:
        print(f"❌ Missing indicators: {missing}")
        return False
    print(f"✓ All {len(expected_indicators)} indicators listed")
    return True

def check_momentum_exports():
    """Check that __init__.py exports all indicators."""
    with open("../DiscoveryEngine/indicators/momentum/__init__.py", "r") as f:
        content = f.read()

    if "__all__" not in content:
        print("❌ __all__ not found in __init__.py")
        return False

    # Count exports
    exports = content.split("__all__")[1].split("]")[0].count("'")
    if exports < 16:
        print(f"❌ Only {exports} indicators exported (expected 16)")
        return False
    print(f"✓ {exports} indicators exported in __init__.py")
    return True

def check_rst_sections():
    """Check that major sections are present."""
    required_sections = [
        "Overview",
        "Wave 2 Migration Results",
        "Momentum Indicators",
        "Indicator List",
        "Implementation Status",
        "Usage Examples",
        "Integration with DiscoveryEngine",
        "Testing",
        "Migration Notes",
    ]

    with open("momentum.rst", "r") as f:
        content = f.read()

    missing = []
    for section in required_sections:
        if section not in content:
            missing.append(section)

    if missing:
        print(f"❌ Missing sections: {missing}")
        return False
    print(f"✓ All {len(required_sections)} major sections present")
    return True

def check_code_examples():
    """Check that code examples are present."""
    with open("momentum.rst", "r") as f:
        content = f.read()

    if ".. code-block:: python" not in content:
        print("❌ No code examples found")
        return False

    code_blocks = content.count(".. code-block:: python")
    if code_blocks < 2:
        print(f"❌ Only {code_blocks} code blocks (expected at least 2)")
        return False
    print(f"✓ {code_blocks} code examples present")
    return True

def main():
    """Run all verification checks."""
    print("Verifying Momentum Documentation (Wave 2)")
    print("=" * 50)

    checks = [
        check_momentum_rst_exists(),
        check_momentum_in_toctree(),
        check_automodule_directive(),
        check_indicator_list(),
        check_momentum_exports(),
        check_rst_sections(),
        check_code_examples(),
    ]

    print("=" * 50)
    passed = sum(checks)
    total = len(checks)
    print(f"\nResults: {passed}/{total} checks passed")

    if passed == total:
        print("✅ All verification checks passed!")
        return 0
    else:
        print("❌ Some verification checks failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())
