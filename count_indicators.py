#!/usr/bin/env python
"""Count indicator files in each category directory."""

from pathlib import Path

def count_indicators():
    categories = ['trigger', 'baseline', 'volume', 'trend', 'momentum', 'volatility', 'pilot']
    total = 0

    print("=" * 60)
    print("Indicator File Count by Category")
    print("=" * 60)

    for category in categories:
        cat_path = Path(f'DiscoveryEngine/indicators/{category}')
        if not cat_path.exists():
            print(f"{category}: DIRECTORY NOT FOUND")
            continue

        py_files = [f for f in cat_path.glob('*.py') if f.name != '__init__.py']
        count = len(py_files)
        total += count
        print(f"{category}: {count} files")

    print("=" * 60)
    print(f"Total: {total} indicator files")
    print("=" * 60)

if __name__ == "__main__":
    count_indicators()
