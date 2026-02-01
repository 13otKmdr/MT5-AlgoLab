#!/usr/bin/env python
"""Test hot-reload functionality for IndicatorRegistry"""

from DiscoveryEngine.indicators.registry import IndicatorRegistry

def test_hot_reload():
    """Test that reload() clears and reloads the registry correctly"""
    print("Testing hot-reload functionality...")

    # Load indicators initially
    IndicatorRegistry.load_all()
    before = len(IndicatorRegistry.list_indicators())
    print(f"Initial load: {before} indicators")

    # Reload the registry
    IndicatorRegistry.reload()
    after = len(IndicatorRegistry.list_indicators())
    print(f"After reload: {after} indicators")

    # Verify the counts match
    if before == after:
        print(f"✓ SUCCESS: Hot-reload works correctly ({before} -> {after})")
        return True
    else:
        print(f"✗ FAILURE: Hot-reload count mismatch ({before} -> {after})")
        return False

if __name__ == "__main__":
    success = test_hot_reload()
    exit(0 if success else 1)
