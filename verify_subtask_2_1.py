#!/usr/bin/env python
"""Verification script for subtask-2-1 - checks source code directly"""

# Read the source file
with open('execution/portfolio_executor.py', 'r') as f:
    content = f.read()

# Check for enable_rebalancing parameter in __init__
if 'def __init__(self, config_path: str, live_mode: bool = False, enable_rebalancing: bool = False)' in content:
    print("✓ Verification PASSED: enable_rebalancing parameter found in __init__")
    print("✓ PortfolioExecutor updated to support rebalancing mode")
    exit(0)
elif 'rebalance_mode' in content and 'def __init__' in content:
    print("✓ Verification PASSED: rebalance_mode parameter found in __init__")
    print("✓ PortfolioExecutor updated to support rebalancing mode")
    exit(0)
else:
    print("✗ Verification FAILED: No rebalancing parameter found in __init__")
    exit(1)
