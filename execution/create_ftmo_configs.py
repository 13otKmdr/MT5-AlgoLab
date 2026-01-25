"""
Generate discovery configs for all 7 FTMO symbol groups.
"""
import json
from pathlib import Path

config_dir = Path(__file__).parent.parent / 'DiscoveryEngine' / 'config'

# Define the 7 groups with their symbols (without .sim suffix)
groups = {
    'commodities': ['XAUG26', 'XAUJ26', 'USOILH26'],
    'indices': ['US500H26', 'US100H26', 'US30H26'],
    'crypto': ['BTCF26'],
    'spot_fx_tier1': ['EURUSD', 'AUDUSD', 'USDCAD', 'USDCHF', 'NZDUSD', 'AUDCAD', 'USDSEK', 'AUDCHF', 'CADCHF', 'EURAUD', 'EURCAD', 'EURCHF', 'EURNZD', 'EURSEK', 'NZDCAD', 'NZDCHF'],
    'spot_fx_tier2': ['USDJPY', 'GBPUSD', 'EURJPY', 'GBPJPY', 'EURGBP', 'USDSGD', 'USDPLN', 'USDHUF', 'USDCZK', 'USDCNH', 'AUDJPY', 'AUDNZD', 'CADJPY', 'CHFJPY', 'EURCZK', 'EURHUF', 'EURPLN', 'GBPAUD', 'GBPCAD', 'GBPCHF'],
    'spot_fx_tier3': ['EURNOK', 'USDZAR', 'USDNOK'],
    'spot_fx_tier4': ['USDMXN']
}

# Common indicator settings
trigger_indicators = [
    {'name': 'CCI', 'signal_type': 'cross_zero', 'param_ranges': {'period': [14, 28, 2]}},
    {'name': 'TRIX', 'signal_type': 'cross_zero', 'param_ranges': {'period': [10, 20, 2]}},
    {'name': 'ImpulseMACD', 'signal_type': 'cross_zero', 'param_ranges': {}},
    {'name': 'AwesomeOscillator', 'signal_type': 'cross_zero', 'param_ranges': {}},
    {'name': 'Momentum', 'signal_type': 'cross_zero', 'param_ranges': {'period': [10, 20, 2]}},
    {'name': 'ROC', 'signal_type': 'cross_zero', 'param_ranges': {'period': [10, 16, 2]}},
    {'name': 'WilliamsR', 'signal_type': 'cross_level', 'threshold': -50.0, 'param_ranges': {'period': [10, 20, 2]}},
    {'name': 'Stochastic', 'signal_type': 'cross_level', 'threshold': 50.0, 'param_ranges': {'k_period': [10, 18, 2]}},
    {'name': 'PPO', 'signal_type': 'cross_zero', 'param_ranges': {}},
    {'name': 'Aroon', 'signal_type': 'cross_zero', 'param_ranges': {'period': [12, 18, 2]}},
    {'name': 'DMI', 'signal_type': 'cross_zero', 'param_ranges': {'period': [12, 18, 2]}},
    {'name': 'Vortex', 'signal_type': 'cross_zero', 'param_ranges': {'period': [12, 18, 2]}}
]

confirmations = [
    {'name': 'ADX', 'signal_type': 'threshold', 'threshold': 25.0, 'param_ranges': {'period': [12, 20, 2]}},
    {'name': 'DMI', 'signal_type': 'cross_zero', 'param_ranges': {'period': [12, 18, 2]}},
    {'name': 'Vortex', 'signal_type': 'cross_zero', 'param_ranges': {'period': [12, 18, 2]}},
    {'name': 'CCI', 'signal_type': 'cross_zero', 'param_ranges': {'period': [16, 24, 2]}},
    {'name': 'Stochastic', 'signal_type': 'cross_level', 'threshold': 50.0, 'param_ranges': {'k_period': [12, 18, 2]}}
]

baselines = [
    {'name': 'SMA', 'param_ranges': {'period': [50, 150, 50]}},
    {'name': 'EMA', 'param_ranges': {'period': [50, 100, 50]}},
    {'name': 'HullMA', 'param_ranges': {'period': [20, 100, 20]}},
    {'name': 'ZLEMA', 'param_ranges': {'period': [20, 100, 20]}}
]

volumes = [
    {'name': 'WAE', 'threshold': 0.0, 'param_ranges': {'sensitivity': [100, 200, 50]}},
    {'name': 'MFI', 'threshold': 50.0, 'param_ranges': {'period': [10, 20, 5]}},
    {'name': 'OBV', 'threshold': 0.0, 'param_ranges': {}},
    {'name': 'CMF', 'threshold': 0.0, 'param_ranges': {'period': [10, 20, 5]}}
]


def create_configs():
    created_files = []

    for group_name, symbols in groups.items():
        group_title = group_name.replace('_', ' ').title()

        # Trigger config
        trigger_config = {
            'description': f'Stage 1: Trigger Discovery - {group_title} H1',
            'symbol_settings': {
                'symbols': symbols,
                'timeframe': 'H1',
                'data_count': 5000,
                'forward_bars': 14
            },
            'output_file': f'trigger_analysis_{group_name}_H1.json',
            'top_n_per_symbol': 0,
            'ranking_method': 'signal_weighted_score',
            'indicators': trigger_indicators
        }

        # Confirmation config
        conf_config = {
            'description': f'Stage 2: Confirmation Discovery - {group_title} H1',
            'symbol_settings': {
                'symbols': symbols,
                'timeframe': 'H1',
                'data_count': 5000,
                'forward_bars': 14
            },
            'trigger_results_file': f'trigger_analysis_{group_name}_H1.json',
            'output_file': f'confirmation_analysis_{group_name}_H1.json',
            'top_n_per_symbol': 0,
            'ranking_method': 'signal_weighted_score',
            'confirmations': confirmations
        }

        # Baseline config
        baseline_config = {
            'description': f'Stage 3: Baseline Discovery - {group_title} H1',
            'symbol_settings': {
                'symbols': symbols,
                'timeframe': 'H1',
                'data_count': 5000,
                'forward_bars': 14
            },
            'confirmation_results_file': f'confirmation_analysis_{group_name}_H1.json',
            'output_file': f'baseline_analysis_{group_name}_H1.json',
            'top_n_per_symbol': 0,
            'ranking_method': 'average_score',
            'baselines': baselines
        }

        # Volume config
        volume_config = {
            'description': f'Stage 4: Volume Discovery - {group_title} H1',
            'symbol_settings': {
                'symbols': symbols,
                'timeframe': 'H1',
                'data_count': 5000,
                'forward_bars': 14
            },
            'baseline_results_file': f'baseline_analysis_{group_name}_H1.json',
            'output_file': f'volume_analysis_{group_name}_H1.json',
            'top_n_per_symbol': 0,
            'ranking_method': 'average_score',
            'volumes': volumes
        }

        # Write configs
        for stage, config in [('trigger', trigger_config), ('confirmation', conf_config),
                               ('baseline', baseline_config), ('volume', volume_config)]:
            filename = f'{stage}_analyzer_{group_name}_H1.json'
            filepath = config_dir / filename
            with open(filepath, 'w') as f:
                json.dump(config, f, indent=4)
            created_files.append(filename)

    return created_files


if __name__ == '__main__':
    files = create_configs()
    print(f'Created {len(files)} config files:')
    for f in sorted(files):
        print(f'  - {f}')
