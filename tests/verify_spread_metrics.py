"""
Quick verification script for spread breakdown metrics
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from StrategyFactory.backtesting.metrics import PerformanceMetrics
from StrategyFactory.backtesting.position import Position
from datetime import datetime

# Create mock positions with spread costs
class MockPosition:
    def __init__(self, profit, pips, entry_spread, exit_spread):
        self.profit = profit
        self.pips = pips
        self.entry_spread_cost = entry_spread
        self.exit_spread_cost = exit_spread
        self.total_spread_cost = entry_spread + exit_spread
        self.entry_time = datetime(2024, 1, 1, 10, 0)
        self.exit_time = datetime(2024, 1, 1, 11, 0)

    def is_winner(self):
        return self.profit > 0

    def get_hold_time(self):
        return 3600  # 1 hour in seconds

# Create test positions
positions = [
    MockPosition(profit=100, pips=10, entry_spread=0.5, exit_spread=0.3),
    MockPosition(profit=-50, pips=-5, entry_spread=0.6, exit_spread=0.4),
    MockPosition(profit=150, pips=15, entry_spread=0.4, exit_spread=0.2),
]

# Calculate metrics
metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

# Verify spread breakdown metrics
print("=== Spread Breakdown Metrics Verification ===")
print(f"Total Entry Spread Cost: {metrics.get('total_entry_spread_cost', 'NOT FOUND'):.2f}")
print(f"Total Exit Spread Cost: {metrics.get('total_exit_spread_cost', 'NOT FOUND'):.2f}")
print(f"Total Spread Cost: {metrics.get('total_spread_cost', 'NOT FOUND'):.2f}")
print(f"Avg Entry Spread Cost: {metrics.get('avg_entry_spread_cost', 'NOT FOUND'):.2f}")
print(f"Avg Exit Spread Cost: {metrics.get('avg_exit_spread_cost', 'NOT FOUND'):.2f}")
print(f"Avg Spread Cost: {metrics.get('avg_spread_cost', 'NOT FOUND'):.2f}")
print()

# Verify values
expected_entry_total = 0.5 + 0.6 + 0.4  # 1.5
expected_exit_total = 0.3 + 0.4 + 0.2   # 0.9
expected_total = 1.5 + 0.9              # 2.4

print("=== Verification ===")
assert metrics['total_entry_spread_cost'] == expected_entry_total, f"Entry total mismatch: {metrics['total_entry_spread_cost']} != {expected_entry_total}"
assert metrics['total_exit_spread_cost'] == expected_exit_total, f"Exit total mismatch: {metrics['total_exit_spread_cost']} != {expected_exit_total}"
assert metrics['total_spread_cost'] == expected_total, f"Total mismatch: {metrics['total_spread_cost']} != {expected_total}"
assert metrics['avg_entry_spread_cost'] == expected_entry_total / 3, f"Entry avg mismatch"
assert metrics['avg_exit_spread_cost'] == expected_exit_total / 3, f"Exit avg mismatch"
assert metrics['avg_spread_cost'] == expected_total / 3, f"Total avg mismatch"

print("✓ All spread breakdown metrics verified successfully!")
print(f"✓ total_entry_spread_cost: {metrics['total_entry_spread_cost']} (expected: {expected_entry_total})")
print(f"✓ total_exit_spread_cost: {metrics['total_exit_spread_cost']} (expected: {expected_exit_total})")
print(f"✓ total_spread_cost: {metrics['total_spread_cost']} (expected: {expected_total})")
print(f"✓ avg_entry_spread_cost: {metrics['avg_entry_spread_cost']} (expected: {expected_entry_total / 3:.2f})")
print(f"✓ avg_exit_spread_cost: {metrics['avg_exit_spread_cost']} (expected: {expected_exit_total / 3:.2f})")
print(f"✓ avg_spread_cost: {metrics['avg_spread_cost']} (expected: {expected_total / 3:.2f})")
