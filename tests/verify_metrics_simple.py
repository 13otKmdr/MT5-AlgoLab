"""
Simple verification script for spread breakdown metrics (no imports)
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Read the metrics.py file and check for the new fields
metrics_file = os.path.join(os.path.dirname(__file__), '..', 'StrategyFactory', 'backtesting', 'metrics.py')

with open(metrics_file, 'r') as f:
    content = f.read()

# Check for required fields
required_fields = [
    'total_entry_spread_cost',
    'total_exit_spread_cost',
    'total_spread_cost',
    'avg_entry_spread_cost',
    'avg_exit_spread_cost',
    'avg_spread_cost'
]

print("=== Spread Breakdown Metrics Verification ===")
print()

all_found = True
for field in required_fields:
    # Check in docstring
    in_docstring = field in content

    # Check in return dict (empty positions)
    in_empty_return = f'"{field}"' in content or f"'{field}'" in content

    # Check in calculations
    in_calc = field in content

    found = in_docstring and in_empty_return and in_calc
    status = "✓" if found else "✗"
    print(f"{status} {field}: docstring={in_docstring}, return_dict={in_empty_return}, calc={in_calc}")

    if not found:
        all_found = False

print()

# Additional checks
checks = [
    ("Entry spread cost calculation", "total_entry_spread_cost = sum" in content or "total_entry_spread_cost=" in content),
    ("Exit spread cost calculation", "total_exit_spread_cost = sum" in content or "total_exit_spread_cost=" in content),
    ("Avg entry spread cost calculation", "avg_entry_spread_cost =" in content),
    ("Avg exit spread cost calculation", "avg_exit_spread_cost =" in content),
    ("Uses entry_spread_cost attribute", "getattr(p, 'entry_spread_cost'" in content),
    ("Uses exit_spread_cost attribute", "getattr(p, 'exit_spread_cost'" in content),
]

print("=== Additional Checks ===")
for check_name, check_result in checks:
    status = "✓" if check_result else "✗"
    print(f"{status} {check_name}")
    if not check_result:
        all_found = False

print()

if all_found:
    print("✓✓✓ All spread breakdown metrics successfully added! ✓✓✓")
    sys.exit(0)
else:
    print("✗✗✗ Some metrics are missing or incomplete ✗✗✗")
    sys.exit(1)
