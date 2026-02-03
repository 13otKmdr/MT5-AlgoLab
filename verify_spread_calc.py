#!/usr/bin/env python
"""Verification script for subtask-2-3"""
from StrategyFactory.backtesting.spread_calculator import SpreadCalculator

# Test with simple dict config
print("Test 1: Simple dict config with news_multiplier")
calc = SpreadCalculator({'news_multiplier': 2.0})
result = calc.get_spread('EURUSD', '2024-01-15 14:30:00', has_news=True)
print(f"Result: {result}")
print(f"Expected: 2.0 (base_spread * multiplier)")
print(f"Match: {result == 2.0}")

print("\nTest 2: Check news auto-detection (if news_loader available)")
# Test that news_loader can be initialized
try:
    from DiscoveryEngine.bridge.news_calendar_loader import NewsCalendarLoader
    print("NewsCalendarLoader import: OK")

    # Test with news_loader
    calc2 = SpreadCalculator(
        config_path=None,
        news_data_dir="data/news",
        news_hours_before=2,
        news_hours_after=2
    )
    print(f"SpreadCalculator with news_loader: OK")
    print(f"News loader available: {calc2.news_loader is not None}")
except Exception as e:
    print(f"NewsCalendarLoader test: {e}")

print("\n✓ Verification complete")
