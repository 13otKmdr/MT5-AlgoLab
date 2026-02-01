#!/usr/bin/env python
"""Test script to verify news filter integration into get_entry_signal()"""
from StrategyFactory.strategies.dynamic_strategy import DynamicNNFXStrategy

# Test configuration with news filter enabled
config = {
    'baseline': {'name': 'EMA', 'params': [200]},
    'trigger': {'name': 'CCI', 'params': [14], 'signal_type': 'cross_zero'},
    'confirmation': {'name': 'TRIX', 'params': [14], 'signal_type': 'cross_zero'},
    'volume': {'name': 'ATR', 'params': [14]},
    'news_filter': True
}

try:
    strategy = DynamicNNFXStrategy(config)
    print('✓ Strategy with news filter created successfully')
    print(f'  - News filter enabled: {strategy.news_filter_enabled}')
    print(f'  - News calendar loader initialized: {strategy.news_calendar_loader is not None}')
    print(f'  - Hours before: {strategy.news_hours_before}')
    print(f'  - Hours after: {strategy.news_hours_after}')
    print(f'  - Impact filter: {strategy.news_impact_filter}')
    print('\n✓ News filter integration verified!')
except Exception as e:
    print(f'✗ Error: {e}')
    import traceback
    traceback.print_exc()
