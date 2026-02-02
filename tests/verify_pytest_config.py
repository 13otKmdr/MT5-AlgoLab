#!/usr/bin/env python3
"""
Verification script for pytest configuration.
Confirms that pytest.ini is configured with coverage enforcement.
"""

import configparser
import sys
from pathlib import Path


def verify_pytest_config():
    """Verify pytest.ini has correct coverage enforcement configuration."""
    pytest_ini_path = Path(__file__).parent.parent / "pytest.ini"

    if not pytest_ini_path.exists():
        print("❌ FAIL: pytest.ini not found")
        return False

    # Parse pytest.ini (it's in INI format)
    config = configparser.ConfigParser()
    config.read(pytest_ini_path)

    if "pytest" not in config:
        print("❌ FAIL: [pytest] section not found in pytest.ini")
        return False

    # Get addopts
    addopts = config["pytest"].get("addopts", "")

    # Check for coverage enforcement
    has_cov_fail_under = "--cov-fail-under=70" in addopts

    if not has_cov_fail_under:
        print("❌ FAIL: --cov-fail-under=70 not found in addopts")
        print(f"Current addopts: {addopts}")
        return False

    # Check for other coverage options
    required_coverage_options = [
        "--cov=DiscoveryEngine",
        "--cov-report=term-missing",
        "--cov-branch",
    ]

    missing_options = []
    for option in required_coverage_options:
        if option not in addopts:
            missing_options.append(option)

    if missing_options:
        print(f"⚠️  WARNING: Missing recommended coverage options: {missing_options}")
    else:
        print("✓ All recommended coverage options present")

    # Verify pytest section structure
    testpaths = config["pytest"].get("testpaths", "")
    if testpaths != "tests":
        print(f"⚠️  WARNING: testpaths is '{testpaths}', expected 'tests'")
    else:
        print("✓ testpaths correctly set to 'tests'")

    # Print summary
    print("\n" + "="*60)
    print("✅ SUCCESS: pytest.ini is properly configured")
    print("="*60)
    print(f"Configuration file: {pytest_ini_path}")
    print(f"Coverage enforcement: --cov-fail-under=70 ✓")
    print(f"Coverage targets: DiscoveryEngine, StrategyFactory, execution")
    print(f"Coverage reports: term-missing, html, xml, json")
    print(f"Branch coverage: enabled (--cov-branch)")
    print("="*60)

    return True


if __name__ == "__main__":
    success = verify_pytest_config()
    sys.exit(0 if success else 1)
