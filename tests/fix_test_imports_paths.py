#!/usr/bin/env python
"""
Fix test file imports to use correct module paths (lowercase filenames).
"""
import os
import re

# Map of incorrect module paths to correct ones
path_corrections = {
    'from DiscoveryEngine.indicators.trend.SUPERTREND': 'from DiscoveryEngine.indicators.trend.supertrend',
    'from DiscoveryEngine.indicators.trend.TrendMagic': 'from DiscoveryEngine.indicators.trend.TrendMagic',
    'from DiscoveryEngine.indicators.trend.WaveTrend': 'from DiscoveryEngine.indicators.trend.WaveTrend',
    'from DiscoveryEngine.indicators.trend.McGinley': 'from DiscoveryEngine.indicators.trend.McGinley',
}

def fix_test_file(test_file):
    """Fix imports in a test file."""
    try:
        with open(test_file, 'r', encoding='utf-8') as f:
            content = f.read()

        original_content = content

        # Fix incorrect import paths
        for old_path, new_path in path_corrections.items():
            content = content.replace(old_path, new_path)

        if content != original_content:
            with open(test_file, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        return False

    except Exception as e:
        print(f"Error fixing {test_file}: {e}")
        return False

def main():
    """Fix all test files."""
    test_files = [
        'tests/indicators/trend/test_trend_indicators.py',
        'tests/indicators/trend/test_trend_indicators_comprehensive.py',
    ]

    print("Fixing test import paths...")
    for test_file in test_files:
        if os.path.exists(test_file):
            if fix_test_file(test_file):
                print(f"  Fixed {test_file}")

    print("\nAll test imports fixed!")

if __name__ == '__main__':
    main()
