"""
Generate all FTMO category config files for discovery pipeline.
Creates trigger/confirmation/baseline/volume configs for each category and timeframe.
"""
import json
from pathlib import Path

# Symbol mappings (without .sim suffix - added at runtime by symbol_config.py)
CATEGORIES = {
    "commodities": ["XAUG26", "XAUJ26", "USOILH26"],
    "indices": ["US500H26", "US100H26", "US30H26"],
    "spot_fx_tier1": [
        "EURUSD", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD", "AUDCAD",
        "USDSEK", "AUDCHF", "CADCHF", "EURAUD", "EURCAD", "EURCHF",
        "EURNZD", "EURSEK", "NZDCAD", "NZDCHF"
    ],
    "spot_fx_tier2": [
        "USDJPY", "GBPUSD", "EURJPY", "GBPJPY", "EURGBP", "USDSGD",
        "USDPLN", "USDHUF", "USDCZK", "USDCNH", "AUDJPY", "AUDNZD",
        "CADJPY", "CHFJPY", "EURCZK", "EURHUF", "EURPLN", "GBPAUD",
        "GBPCAD", "GBPCHF"
    ],
    "spot_fx_tier3": ["EURNOK", "USDZAR", "USDNOK"],
    "spot_fx_tier4": ["USDMXN"]
}

TIMEFRAMES = ["H1", "H4", "D1"]

# Indicator configs (same for all categories)
TRIGGER_INDICATORS = [
    {"name": "CCI", "signal_type": "cross_zero", "param_ranges": {"period": [14, 28, 2]}},
    {"name": "TRIX", "signal_type": "cross_zero", "param_ranges": {"period": [10, 20, 2]}},
    {"name": "ImpulseMACD", "signal_type": "cross_zero", "param_ranges": {}},
    {"name": "FisherTransform", "signal_type": "cross_zero", "param_ranges": {"period": [8, 14, 2]}},
    {"name": "AwesomeOscillator", "signal_type": "cross_zero", "param_ranges": {}},
    {"name": "Momentum", "signal_type": "cross_zero", "param_ranges": {"period": [10, 20, 2]}},
    {"name": "ROC", "signal_type": "cross_zero", "param_ranges": {"period": [10, 16, 2]}},
    {"name": "WilliamsR", "signal_type": "cross_level", "threshold": -50.0, "param_ranges": {"period": [10, 20, 2]}},
    {"name": "Stochastic", "signal_type": "cross_level", "threshold": 50.0, "param_ranges": {"k_period": [10, 18, 2]}},
    {"name": "QQE", "signal_type": "threshold", "threshold": 50.0, "param_ranges": {"period": [10, 18, 2]}},
    {"name": "PPO", "signal_type": "cross_zero", "param_ranges": {}},
    {"name": "Aroon", "signal_type": "cross_zero", "param_ranges": {"period": [12, 18, 2]}},
    {"name": "SchaffTrendCycle", "signal_type": "cross_level", "threshold": 50.0, "param_ranges": {}},
    {"name": "ADX", "signal_type": "threshold", "threshold": 25.0, "param_ranges": {"period": [12, 18, 2]}},
    {"name": "DMI", "signal_type": "cross_zero", "param_ranges": {"period": [12, 18, 2]}},
    {"name": "Vortex", "signal_type": "cross_zero", "param_ranges": {"period": [12, 18, 2]}}
]

CONFIRMATIONS = [
    {"name": "ADX", "signal_type": "threshold", "threshold": 25.0, "param_ranges": {"period": [12, 20, 2]}},
    {"name": "DMI", "signal_type": "cross_zero", "param_ranges": {"period": [12, 18, 2]}},
    {"name": "Vortex", "signal_type": "cross_zero", "param_ranges": {"period": [12, 18, 2]}},
    {"name": "CCI", "signal_type": "cross_zero", "param_ranges": {"period": [16, 24, 2]}},
    {"name": "Stochastic", "signal_type": "cross_level", "threshold": 50.0, "param_ranges": {"k_period": [12, 18, 2]}}
]

BASELINES = [
    {"name": "EMA", "param_ranges": {"period": [50, 200, 50]}},
    {"name": "HullMA", "param_ranges": {"period": [20, 100, 20]}},
    {"name": "SMA", "param_ranges": {"period": [50, 200, 50]}},
    {"name": "KAMA", "param_ranges": {"period": [10, 30, 10]}},
    {"name": "ZLEMA", "param_ranges": {"period": [20, 100, 20]}}
]

VOLUMES = [
    {"name": "WAE", "threshold": 0.0, "param_ranges": {"sensitivity": [100, 200, 50]}},
    {"name": "MFI", "threshold": 50.0, "param_ranges": {"period": [10, 20, 5]}},
    {"name": "OBV", "threshold": 0.0, "param_ranges": {}},
    {"name": "CMF", "threshold": 0.0, "param_ranges": {"period": [10, 20, 5]}}
]


def create_trigger_config(category: str, symbols: list, timeframe: str, config_dir: Path):
    """Create trigger analyzer config"""
    data_count = 500  # Historical extension provides depth
    
    config = {
        "description": f"{category.replace('_', ' ').title()} Trigger Analyzer - {timeframe} Timeframe",
        "symbol_settings": {
            "symbols": symbols,
            "timeframe": timeframe,
            "data_count": data_count,
            "forward_bars": 14
        },
        "output_file": f"trigger_analysis_{category}_{timeframe}.json",
        "top_n_per_symbol": 10,
        "indicators": TRIGGER_INDICATORS
    }
    
    output_path = config_dir / f"trigger_analyzer_{category}_{timeframe}.json"
    with open(output_path, 'w') as f:
        json.dump(config, f, indent=2)
    print(f"[OK] {output_path.name}")



def create_confirmation_config(category: str, symbols: list, timeframe: str, config_dir: Path):
    """Create confirmation analyzer config"""
    data_count = 500  # Historical extension provides depth
    
    config = {
        "description": f"Stage 2: Confirmation Discovery - {category.replace('_', ' ').title()} {timeframe}",
        "symbol_settings": {
            "symbols": symbols,
            "timeframe": timeframe,
            "data_count": data_count,
            "forward_bars": 14
        },
        "trigger_results_file": f"trigger_analysis_{category}_{timeframe}.json",
        "output_file": f"confirmation_analysis_{category}_{timeframe}.json",
        "top_n_per_symbol": 5,
        "confirmations": CONFIRMATIONS
    }
    
    output_path = config_dir / f"confirmation_analyzer_{category}_{timeframe}.json"
    with open(output_path, 'w') as f:
        json.dump(config, f, indent=2)
    print(f"[OK] {output_path.name}")


def create_baseline_config(category: str, symbols: list, timeframe: str, config_dir: Path):
    """Create baseline analyzer config"""
    data_count = 500  # Historical extension provides depth
    
    config = {
        "description": f"Stage 3: Baseline Discovery - {category.replace('_', ' ').title()} {timeframe}",
        "symbol_settings": {
            "symbols": symbols,
            "timeframe": timeframe,
            "data_count": data_count,
            "forward_bars": 14
        },
        "confirmation_results_file": f"confirmation_analysis_{category}_{timeframe}.json",
        "output_file": f"baseline_analysis_{category}_{timeframe}.json",
        "top_n_per_symbol": 5,
        "baselines": BASELINES
    }
    
    output_path = config_dir / f"baseline_analyzer_{category}_{timeframe}.json"
    with open(output_path, 'w') as f:
        json.dump(config, f, indent=2)
    print(f"[OK] {output_path.name}")


def create_volume_config(category: str, symbols: list, timeframe: str, config_dir: Path):
    """Create volume analyzer config"""
    data_count = 500  # Historical extension provides depth
    
    config = {
        "description": f"Stage 4: Volume Discovery - {category.replace('_', ' ').title()} {timeframe}",
        "symbol_settings": {
            "symbols": symbols,
            "timeframe": timeframe,
            "data_count": data_count,
            "forward_bars": 14
        },
        "baseline_results_file": f"baseline_analysis_{category}_{timeframe}.json",
        "output_file": f"volume_analysis_{category}_{timeframe}.json",
        "top_n_per_symbol": 3,
        "volumes": VOLUMES
    }
    
    output_path = config_dir / f"volume_analyzer_{category}_{timeframe}.json"
    with open(output_path, 'w') as f:
        json.dump(config, f, indent=2)
    print(f"[OK] {output_path.name}")


def main():
    project_root = Path(__file__).parent.parent
    config_dir = project_root / "DiscoveryEngine" / "config"
    
    print("Generating FTMO category config files...")
    print(f"Output directory: {config_dir}\n")
    
    total = 0
    for category, symbols in CATEGORIES.items():
        print(f"\n{category.upper()} ({len(symbols)} symbols)")
        for timeframe in TIMEFRAMES:
            create_trigger_config(category, symbols, timeframe, config_dir)
            create_confirmation_config(category, symbols, timeframe, config_dir)
            create_baseline_config(category, symbols, timeframe, config_dir)
            create_volume_config(category, symbols, timeframe, config_dir)
            total += 4
    
    print(f"\n[SUCCESS] Created {total} config files")


if __name__ == "__main__":
    main()
