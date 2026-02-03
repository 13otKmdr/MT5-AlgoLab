#!/usr/bin/env python
"""
Batch transpiler for momentum indicators (Wave 2)
"""
import json
import subprocess
import os
import sys
from pathlib import Path

def load_momentum_indicators():
    """Load momentum indicators from inventory"""
    with open('DiscoveryEngine/database/mq5_indicator_inventory.json') as f:
        data = json.load(f)

    momentum = [i for i in data['indicators'] if i['category'] == 'momentum']
    return momentum

def get_unique_indicators(indicators):
    """Get unique indicators (avoid duplicates by name)"""
    seen = {}
    for ind in indicators:
        # Use name as key to avoid duplicates
        # Clean names that have special characters
        clean_name = ind['name'].replace("'", "").replace(" ", "_")
        if clean_name not in seen:
            seen[clean_name] = ind
    return list(seen.values())

def transpile_indicator(mq5_path, output_path, indicator_type='trigger'):
    """Transpile a single .mq5 file to Python"""
    try:
        # Resolve full path
        full_mq5_path = Path(f"MT5/Indicators/{mq5_path}")

        if not full_mq5_path.exists():
            print(f"  ⚠ File not found: {mq5_path}")
            return False

        # Create output directory if needed
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # Run transpiler
        cmd = [
            sys.executable,
            'tools/transpiler/transpile.py',
            str(full_mq5_path),
            '--output', output_path,
            '--type', indicator_type,
            '--validate'
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

        if result.returncode == 0:
            print(f"  ✓ Transpiled: {mq5_path} -> {output_path}")
            return True
        else:
            print(f"  ✗ Failed: {mq5_path}")
            print(f"    Error: {result.stderr}")
            return False

    except Exception as e:
        print(f"  ✗ Exception: {mq5_path} - {e}")
        return False

def main():
    print("=" * 60)
    print("Wave 2: Momentum Indicator Transpilation")
    print("=" * 60)

    # Load momentum indicators
    indicators = load_momentum_indicators()
    print(f"\nFound {len(indicators)} momentum indicators")

    # Get unique indicators
    unique = get_unique_indicators(indicators)
    print(f"After deduplication: {len(unique)} unique indicators")

    # Transpile each indicator
    results = {
        'success': [],
        'failed': [],
        'not_found': []
    }

    for ind in unique:
        name = ind['name'].replace("'", "").replace(" ", "_").replace("-", "_")
        mq5_path = ind['mq5_path']

        # Generate output path
        # Clean the name for filename
        clean_name = name.replace("/", "_").replace("\\", "_")
        output_path = f"DiscoveryEngine/indicators/momentum/{clean_name.lower()}.py"

        print(f"\nTranspiling: {ind['name']}")
        success = transpile_indicator(mq5_path, output_path, indicator_type='trigger')

        if success:
            results['success'].append(ind['name'])
        else:
            if not Path(f"MT5/Indicators/{mq5_path}").exists():
                results['not_found'].append(ind['name'])
            else:
                results['failed'].append(ind['name'])

    # Print summary
    print("\n" + "=" * 60)
    print("TRANSPILATION SUMMARY")
    print("=" * 60)
    print(f"✓ Success: {len(results['success'])}")
    print(f"✗ Failed: {len(results['failed'])}")
    print(f"⚠ Not found: {len(results['not_found'])}")

    if results['failed']:
        print("\nFailed indicators:")
        for name in results['failed']:
            print(f"  - {name}")

    if results['not_found']:
        print("\nNot found indicators:")
        for name in results['not_found']:
            print(f"  - {name}")

    # Save results
    with open('DiscoveryEngine/database/momentum_transpilation_results.json', 'w') as f:
        json.dump(results, f, indent=2)

    print(f"\nResults saved to: DiscoveryEngine/database/momentum_transpilation_results.json")

    return 0 if len(results['failed']) == 0 else 1

if __name__ == '__main__':
    sys.exit(main())
