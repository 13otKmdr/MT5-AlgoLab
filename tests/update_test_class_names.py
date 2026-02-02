#!/usr/bin/env python
"""
Update all class name references in test files to match actual class names.
"""
import os
import re

# Mapping of old names to new names
class_mappings = {
    # Momentum indicators
    'AnchoredMomentum': 'ANCHOREDMOMENTUM',
    'Fibonacci_Channel': 'FIBONACCI_DAILY_CHANNELS',
    'Price_Momentum_Oscillator': 'PRICE_MOMENTUM_OSCILLATOR',
    'Squeeze_Momentum_Indicator': 'SQUEEZE_MOMENTUM_INDICATOR',
    'Polychromatic_momentum___extended': 'POLYCHROMATIC_MOMENTUM___EXTENDED',
    'RecursiveMA': 'RECURSIVE_MA',
    'Schaff_trend_cycle___nlma': 'SCHAFF_TREND_CYCLE_NLMA',
    'Schaff_trend_Jurik_volty_adaptive_RSX': 'SCHAFF_TREND_JURIK_VOLTY_ADAPTIVE_RSX',
    'TTF': 'TREND_TRIGGER_FACTOR',
    'Trendilo': 'TRENDILO',
    'TrendLord': 'TRENDLORD',
    'Twiggs_Money_Flow': 'TWIGGS_MONEY_FLOW',
    'Volatility_quality': 'VOLATILITY_QUALITY',

    # Trend indicators (from package imports)
    'supertrend': 'SUPERTREND',
}

def update_test_file(test_file):
    """Update all class name references in a test file."""
    try:
        with open(test_file, 'r', encoding='utf-8') as f:
            content = f.read()

        original_content = content

        # Replace all occurrences of old class names with new ones
        for old_name, new_name in class_mappings.items():
            # Replace in imports
            content = re.sub(
                rf'\b{old_name}\b',
                new_name,
                content
            )

        # Only write if content changed
        if content != original_content:
            with open(test_file, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        return False

    except Exception as e:
        print(f"Error updating {test_file}: {e}")
        return False

def main():
    """Update all test files."""
    test_files = [
        'tests/indicators/momentum/test_momentum_indicators.py',
        'tests/indicators/momentum/test_momentum_indicators_comprehensive.py',
        'tests/indicators/trend/test_trend_indicators.py',
        'tests/indicators/trend/test_trend_indicators_comprehensive.py',
    ]

    print("Updating class name references in test files...")
    for test_file in test_files:
        if os.path.exists(test_file):
            if update_test_file(test_file):
                print(f"  Updated {test_file}")
            else:
                print(f"  No changes needed for {test_file}")
        else:
            print(f"  File not found: {test_file}")

    print("\nAll test files updated!")

if __name__ == '__main__':
    main()
