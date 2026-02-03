#!/usr/bin/env python3
"""
Create comprehensive inventory of all .mq5 indicator files.

This script scans the MT5/Indicators directory and creates a detailed
inventory with metadata including file size, category, and complexity.
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Any
from collections import defaultdict


def count_lines_of_code(filepath: str) -> int:
    """Count non-empty, non-comment lines in a file."""
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
            code_lines = 0
            in_block_comment = False
            for line in lines:
                stripped = line.strip()
                # Handle block comments
                if '/*' in stripped:
                    in_block_comment = True
                if '*/' in stripped:
                    in_block_comment = False
                    continue
                if in_block_comment:
                    continue
                # Skip empty lines and line comments
                if not stripped or stripped.startswith('//'):
                    continue
                code_lines += 1
            return code_lines
    except Exception:
        return 0


def extract_dependencies(filepath: str) -> List[str]:
    """Extract #include directives from .mq5 file."""
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            includes = []
            for line in content.split('\n'):
                line = line.strip()
                if line.startswith('#include'):
                    # Extract filename from #include statement
                    if '<' in line:
                        dep = line.split('<')[1].split('>')[0]
                    else:
                        dep = line.split('"')[1].split('"')[0] if '"' in line else 'unknown'
                    includes.append(dep)
            return includes
    except Exception:
        return []


def categorize_indicator(filepath: str) -> str:
    """Categorize indicator based on directory structure and name."""
    path_parts = Path(filepath).parts

    # Check directory-based categorization
    if 'Baseline' in ''.join(path_parts) or 'baseline' in filepath.lower():
        return 'trend'
    elif 'Confirmation' in ''.join(path_parts) or 'confirmation' in filepath.lower():
        return 'momentum'
    elif 'Volume_Volatility' in ''.join(path_parts) or 'volume' in filepath.lower():
        return 'volume'
    elif 'Volatility' in filepath or 'volatility' in filepath.lower():
        return 'volatility'
    elif 'Trigger' in ''.join(path_parts) or 'trigger' in filepath.lower():
        return 'momentum'
    elif 'Examples' in ''.join(path_parts):
        return 'example'

    # Filename-based categorization as fallback
    filename = Path(filepath).name.lower()
    trend_keywords = ['ma', 'average', 'alma', 'hma', 'ema', 'sma', 'tema', 'dema',
                     'kama', 'jma', 'mcginley', 'supertrend', 'baseline', 'trend']
    momentum_keywords = ['rsi', 'cci', 'stochastic', 'macd', 'momentum', 'trix',
                        'roc', 'williams', 'trigger', 'confirmation']
    volatility_keywords = ['atr', 'bollinger', 'keltner', 'donchian', 'volatility',
                          'standard deviation', 'stddev']
    volume_keywords = ['obv', 'mfi', 'ad', 'force', 'volume', 'vwap']

    for kw in trend_keywords:
        if kw in filename:
            return 'trend'
    for kw in momentum_keywords:
        if kw in filename:
            return 'momentum'
    for kw in volatility_keywords:
        if kw in filename:
            return 'volatility'
    for kw in volume_keywords:
        if kw in filename:
            return 'volume'

    return 'uncategorized'


def estimate_complexity(loc: int, dependencies: List[str]) -> str:
    """Estimate complexity based on lines of code and dependencies."""
    if loc < 50:
        return 'simple'
    elif loc < 150:
        return 'medium'
    else:
        return 'complex'


def create_inventory() -> Dict[str, Any]:
    """Create comprehensive inventory of all .mq5 files."""
    indicators_dir = Path('MT5/Indicators')

    if not indicators_dir.exists():
        raise FileNotFoundError(f"Directory not found: {indicators_dir}")

    indicators = []
    category_counts = defaultdict(int)

    # Find all .mq5 files
    mq5_files = sorted(indicators_dir.rglob('*.mq5'))

    for filepath in mq5_files:
        try:
            # Get relative path from MT5/Indicators
            rel_path = filepath.relative_to(indicators_dir)

            # Extract metadata (use as_posix() for consistent path handling)
            loc = count_lines_of_code(str(filepath))
            dependencies = extract_dependencies(str(filepath))
            category = categorize_indicator(str(filepath))
            complexity = estimate_complexity(loc, dependencies)
            file_size = filepath.stat().st_size

            # Extract indicator name from filename
            name = filepath.stem

            indicator_entry = {
                'name': name,
                'mq5_path': rel_path.as_posix(),  # Use forward slashes
                'full_path': str(filepath),
                'category': category,
                'complexity': complexity,
                'dependencies': dependencies if dependencies else ['none'],
                'lines_of_code': loc,
                'file_size_bytes': file_size
            }

            indicators.append(indicator_entry)
            category_counts[category] += 1

        except Exception as e:
            print(f"Warning: Could not process {filepath}: {e}")
            continue

    # Create summary
    inventory = {
        'indicators': indicators,
        'total_count': len(indicators),
        'categories': dict(sorted(category_counts.items())),
        'complexity_breakdown': {
            'simple': sum(1 for i in indicators if i['complexity'] == 'simple'),
            'medium': sum(1 for i in indicators if i['complexity'] == 'medium'),
            'complex': sum(1 for i in indicators if i['complexity'] == 'complex')
        },
        'summary': {
            'total_lines_of_code': sum(i['lines_of_code'] for i in indicators),
            'total_file_size_bytes': sum(i['file_size_bytes'] for i in indicators),
            'avg_lines_per_indicator': sum(i['lines_of_code'] for i in indicators) // len(indicators) if indicators else 0
        }
    }

    return inventory


def main():
    """Main execution function."""
    print("Creating MT5 indicator inventory...")

    try:
        inventory = create_inventory()

        # Ensure output directory exists
        output_dir = Path('DiscoveryEngine/database')
        output_dir.mkdir(parents=True, exist_ok=True)

        # Write inventory JSON
        output_file = output_dir / 'mq5_indicator_inventory.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(inventory, f, indent=2, ensure_ascii=False)

        # Print summary
        print(f"\n✓ Inventory created successfully!")
        print(f"  Total indicators: {inventory['total_count']}")
        print(f"  Categories:")
        for category, count in inventory['categories'].items():
            print(f"    - {category}: {count}")
        print(f"  Complexity breakdown:")
        for complexity, count in inventory['complexity_breakdown'].items():
            print(f"    - {complexity}: {count}")
        print(f"  Total lines of code: {inventory['summary']['total_lines_of_code']:,}")
        print(f"\n  Output: {output_file}")

        return 0

    except Exception as e:
        print(f"\n✗ Error creating inventory: {e}")
        return 1


if __name__ == '__main__':
    exit(main())
