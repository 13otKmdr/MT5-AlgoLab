"""
DiscoveryEngine Indicators Module

This module provides unified access to all indicators in the DiscoveryEngine.
Indicators are organized into categories:

- **trigger**: Momentum-based indicators for entry signals
- **baseline**: Trend-following indicators for baseline context
- **volume**: Volume-based indicators for confirmation
- **trend**: Trend analysis indicators (newly ported)
- **momentum**: Momentum analysis indicators (newly ported)
- **volatility**: Volatility analysis indicators (newly ported)

Usage:
    >>> from DiscoveryEngine.indicators import IndicatorRegistry
    >>> IndicatorRegistry.load_all()
    >>> indicators = IndicatorRegistry.list_indicators()
    >>> print(f"Available indicators: {len(indicators)}")

The registry automatically discovers and loads:
1. Built-in indicators from DiscoveryEngine/indicators/{category}/
2. Custom indicators from ~/.mt5algolab/indicators/
"""

from .registry import IndicatorRegistry

__all__ = ['IndicatorRegistry']

# Version info
__version__ = '1.0.0'
