#!/usr/bin/env python
"""Test script to verify indicator registry loading."""

import sys
sys.path.insert(0, '.')

from DiscoveryEngine.indicators import IndicatorRegistry

def main():
    print("=" * 60)
    print("Testing Indicator Registry")
    print("=" * 60)

    # Load all indicators
    IndicatorRegistry.load_all()

    # Get list of indicators
    indicators = IndicatorRegistry.list_indicators()

    print(f"\nLoaded {len(indicators)} indicators")
    print(f"\nSample indicators (sorted):")
    for i, ind in enumerate(sorted(indicators)[:20]):
        print(f"  {i+1}. {ind}")

    if len(indicators) > 20:
        print(f"  ... and {len(indicators) - 20} more")

    print("\n" + "=" * 60)
    print("Registry test complete")
    print("=" * 60)

if __name__ == "__main__":
    main()
