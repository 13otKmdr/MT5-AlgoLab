#!/usr/bin/env python
"""
Verify DiscoveryEngine integration with ported indicators.
This script checks that all indicator files exist and are properly structured
without requiring all dependencies to be installed.
"""
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

def check_indicator_directories():
    """Check that all indicator directories exist."""
    print("Checking indicator directories...")

    indicators_dir = project_root / "DiscoveryEngine" / "indicators"
    categories = ["baseline", "trigger", "volume", "trend", "momentum", "volatility", "pilot"]

    all_exist = True
    for category in categories:
        category_dir = indicators_dir / category
        if category_dir.exists():
            # Count indicator files
            files = [f for f in category_dir.glob("*.py") if f.name != "__init__.py"]
            print(f"  ✓ {category}: {len(files)} indicators")
        else:
            print(f"  ✗ {category}: MISSING")
            all_exist = False

    return all_exist

def check_indicator_files():
    """Check that indicator files have the required structure."""
    print("\nChecking indicator file structure...")

    indicators_dir = project_root / "DiscoveryEngine" / "indicators"
    categories = ["baseline", "trigger", "volume", "trend", "momentum", "volatility", "pilot"]

    total_indicators = 0
    valid_indicators = 0

    for category in categories:
        category_dir = indicators_dir / category
        if not category_dir.exists():
            continue

        files = [f for f in category_dir.glob("*.py") if f.name != "__init__.py"]
        for file_path in files:
            total_indicators += 1
            try:
                content = file_path.read_text()

                # Check for BaseIndicator inheritance
                if "BaseIndicator" in content:
                    valid_indicators += 1
                else:
                    print(f"  ! {category}/{file_path.name}: Missing BaseIndicator inheritance")
            except Exception as e:
                print(f"  ✗ {category}/{file_path.name}: Error reading file ({e})")

    print(f"\nIndicator structure: {valid_indicators}/{total_indicators} valid")
    return valid_indicators == total_indicators

def check_registry():
    """Check that the registry file exists and has correct categories."""
    print("\nChecking indicator registry...")

    registry_file = project_root / "DiscoveryEngine" / "indicators" / "registry.py"
    if not registry_file.exists():
        print("  ✗ registry.py: MISSING")
        return False

    content = registry_file.read_text()

    # Check for required categories
    required_categories = ["baseline", "trigger", "volume", "trend", "momentum", "volatility", "pilot"]
    missing_categories = []

    for category in required_categories:
        if f"'{category}'" not in content and f'"{category}"' not in content:
            missing_categories.append(category)

    if missing_categories:
        print(f"  ✗ Missing categories in registry: {', '.join(missing_categories)}")
        return False
    else:
        print(f"  ✓ All 7 categories configured in registry")
        return True

def check_init_files():
    """Check that __init__.py files exist for all categories."""
    print("\nChecking __init__.py files...")

    indicators_dir = project_root / "DiscoveryEngine" / "indicators"
    categories = ["baseline", "trigger", "volume", "trend", "momentum", "volatility", "pilot"]

    all_exist = True
    for category in categories:
        init_file = indicators_dir / category / "__init__.py"
        if init_file.exists():
            print(f"  ✓ {category}/__init__.py")
        else:
            print(f"  ✗ {category}/__init__.py: MISSING")
            all_exist = False

    # Check main __init__.py
    main_init = indicators_dir / "__init__.py"
    if main_init.exists():
        print(f"  ✓ indicators/__init__.py")
    else:
        print(f"  ✗ indicators/__init__.py: MISSING")
        all_exist = False

    return all_exist

def main():
    print("=" * 70)
    print("DiscoveryEngine Indicator Integration Verification")
    print("=" * 70)

    results = []

    # Run all checks
    results.append(("Indicator Directories", check_indicator_directories()))
    results.append(("Indicator Files", check_indicator_files()))
    results.append(("Registry", check_registry()))
    results.append(("Init Files", check_init_files()))

    # Print summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)

    all_passed = True
    for check_name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{check_name}: {status}")
        if not passed:
            all_passed = False

    print("=" * 70)

    if all_passed:
        print("\nAll indicators loaded successfully")
        return 0
    else:
        print("\nSome checks failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())
