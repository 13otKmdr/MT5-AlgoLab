#!/usr/bin/env python3
"""
FTMO Environment Verification Script

Verifies that the FTMO environment is correctly configured for discovery and backtesting.
This checks both the env_config.json file and the FTMO_ENV environment variable.

Usage:
    python execution/verify_ftmo_env.py

Exit codes:
    0: All checks passed
    1: Configuration mismatch or errors found
"""
import json
import os
import sys
from pathlib import Path


def check_env_config() -> tuple[bool, str, dict]:
    """
    Check env_config.json configuration.

    Returns:
        (is_valid, message, config_dict)
    """
    config_path = Path(__file__).parent / "env_config.json"

    if not config_path.exists():
        return False, "env_config.json not found", {}

    with open(config_path, "r") as f:
        config = json.load(f)

    current_env = config.get("current_environment", "")
    environments = config.get("environments", {})

    if current_env not in environments:
        return False, f"Invalid current_environment: '{current_env}'", config

    env_settings = environments[current_env]
    suffix = env_settings.get("symbol_suffix", "")

    # For FTMO discovery, we need ftmo_vps environment
    if current_env != "ftmo_vps":
        return False, f"Wrong environment: '{current_env}' (expected 'ftmo_vps')", config

    if suffix != ".sim":
        return False, f"Wrong symbol suffix: '{suffix}' (expected '.sim')", config

    return True, "env_config.json is correctly configured", config


def check_env_variable() -> tuple[bool, str]:
    """
    Check FTMO_ENV environment variable.

    Returns:
        (is_valid, message)
    """
    ftmo_env = os.environ.get("FTMO_ENV", "")

    if not ftmo_env:
        return True, "FTMO_ENV not set (optional - using env_config.json)"

    if ftmo_env == "production":
        return True, "FTMO_ENV='production' (correct for FTMO VPS)"

    return False, f"FTMO_ENV='{ftmo_env}' (should be 'production' or unset)"


def check_consistency(config: dict) -> tuple[bool, str]:
    """
    Check consistency between env_config.json and FTMO_ENV.

    Returns:
        (is_valid, message)
    """
    ftmo_env = os.environ.get("FTMO_ENV", "")
    current_env = config.get("current_environment", "")

    if not ftmo_env:
        return True, "No FTMO_ENV set - env_config.json is primary"

    if ftmo_env == "production" and current_env == "ftmo_vps":
        return True, "FTMO_ENV and env_config.json are consistent"

    if ftmo_env != "production" and current_env == "local":
        return True, "FTMO_ENV and env_config.json are consistent"

    return False, f"Mismatch: FTMO_ENV='{ftmo_env}' but env_config.json current_environment='{current_env}'"


def main():
    """Run all verification checks."""
    print("=" * 60)
    print("FTMO Environment Verification")
    print("=" * 60)
    print()

    all_passed = True

    # Check 1: env_config.json
    print("Check 1: env_config.json")
    print("-" * 60)
    is_valid, message, config = check_env_config()
    status = "✓ PASS" if is_valid else "✗ FAIL"
    print(f"  {status}: {message}")

    if is_valid:
        current_env = config.get("current_environment", "")
        env_settings = config.get("environments", {}).get(current_env, {})
        print(f"  Current environment: {current_env}")
        print(f"  Symbol suffix: '{env_settings.get('symbol_suffix', '')}'")
        print(f"  Description: {env_settings.get('description', 'N/A')}")
    else:
        all_passed = False

    print()

    # Check 2: FTMO_ENV environment variable
    print("Check 2: FTMO_ENV Environment Variable")
    print("-" * 60)
    is_valid, message = check_env_variable()
    status = "✓ PASS" if is_valid else "✗ FAIL"
    print(f"  {status}: {message}")
    ftmo_env_value = os.environ.get("FTMO_ENV", "(not set)")
    print(f"  Current value: {ftmo_env_value}")

    if not is_valid:
        all_passed = False
        print(f"  To fix: set FTMO_ENV=production (Windows) or export FTMO_ENV=production (Linux/Mac)")

    print()

    # Check 3: Consistency
    print("Check 3: Configuration Consistency")
    print("-" * 60)
    is_valid, message = check_consistency(config)
    status = "✓ PASS" if is_valid else "✗ FAIL"
    print(f"  {status}: {message}")

    if not is_valid:
        all_passed = False

    print()

    # Summary
    print("=" * 60)
    if all_passed:
        print("✓ ALL CHECKS PASSED")
        print()
        print("Environment is correctly configured for FTMO discovery.")
        print("Symbol suffix '.sim' will be applied to all symbols.")
        return 0
    else:
        print("✗ SOME CHECKS FAILED")
        print()
        print("Please fix the issues above before running discovery.")
        print()
        print("To switch environments:")
        print("  python execution/switch_environment.py --env ftmo_vps")
        print()
        print("To set FTMO_ENV variable:")
        print("  Windows (Command Prompt): set FTMO_ENV=production")
        print("  Windows (PowerShell): $env:FTMO_ENV='production'")
        print("  Linux/Mac: export FTMO_ENV=production")
        return 1


if __name__ == "__main__":
    sys.exit(main())
