"""
Deep Discovery Utilities
Helper functions to generate configuration files for broad spectrum discovery.
"""
import json
import os
from pathlib import Path

# =============================================================================
# MASTER INDICATOR DEFINITIONS
# =============================================================================
# Grouped by primary function, though many can serve multiple roles.
# Each entry defines the default signal type and parameter ranges for optimization.
# =============================================================================

# 1. TRIGGERS & CONFIRMATION (Momentum/Oscillators)
# These indicators provide directional signals (Entry/Exit)
MOMENTUM_INDICATORS = [
    # Cross Zero Types
    {"name": "CCI", "signal_type": "cross_zero", "param_ranges": {"period": [14, 28, 2]}},
    {"name": "TRIX", "signal_type": "cross_zero", "param_ranges": {"period": [9, 21, 2]}},
    {"name": "ImpulseMACD", "signal_type": "cross_zero", "param_ranges": {"fast": [12], "slow": [26], "signal": [9]}},
    {"name": "FisherTransform", "signal_type": "cross_zero", "param_ranges": {"period": [8, 16, 2]}},
    {"name": "AwesomeOscillator", "signal_type": "cross_zero", "param_ranges": {}},
    {"name": "Momentum", "signal_type": "cross_zero", "param_ranges": {"period": [10, 20, 2]}},
    {"name": "ROC", "signal_type": "cross_zero", "param_ranges": {"period": [9, 21, 3]}},
    {"name": "PPO", "signal_type": "cross_zero", "param_ranges": {"fast": [12], "slow": [26]}},
    {"name": "Aroon", "signal_type": "cross_zero", "param_ranges": {"period": [14, 25, 1]}},
    {"name": "DMI", "signal_type": "cross_zero", "param_ranges": {"period": [14, 30, 4]}},
    {"name": "Vortex", "signal_type": "cross_zero", "param_ranges": {"period": [14, 28, 2]}},
    {"name": "ElderRayBull", "signal_type": "cross_zero", "param_ranges": {"period": [13]}}, # Bull power > 0
    {"name": "ElderRayBear", "signal_type": "cross_zero", "param_ranges": {"period": [13]}}, # Bear power < 0
    {"name": "KlingerOscillator", "signal_type": "cross_zero", "param_ranges": {}},
    {"name": "VolumeOscillator", "signal_type": "cross_zero", "param_ranges": {"fast": [5], "slow": [10]}},
    {"name": "SchaffTrend", "signal_type": "cross_level", "threshold": 50, "param_ranges": {"cycle": [10], "fast": [23], "slow": [50]}},
    {"name": "SchaffTrendCycle", "signal_type": "cross_level", "threshold": 0, "param_ranges": {"period": [10], "fast": [23], "slow": [50]}}, # Output is -50 to 50

    # Cross Level Types (Bound 0-100 or similar)
    {"name": "RSI", "signal_type": "cross_level", "threshold": 50, "param_ranges": {"period": [7, 21, 2]}},
    {"name": "Stochastic", "signal_type": "cross_level", "threshold": 50, "param_ranges": {"k_period": [14, 30, 4]}},
    {"name": "WilliamsR", "signal_type": "cross_level", "threshold": -50, "param_ranges": {"period": [14, 28, 2]}},
    {"name": "QQE", "signal_type": "threshold", "threshold": 50, "param_ranges": {"period": [14, 28, 2]}}, # Using threshold logic 
    {"name": "MFI", "signal_type": "cross_level", "threshold": 50, "param_ranges": {"period": [14, 28, 2]}},
    {"name": "CMF", "signal_type": "cross_zero", "param_ranges": {"period": [20, 40, 5]}},
    {"name": "UltimateOscillator", "signal_type": "cross_level", "threshold": 50, "param_ranges": {}},
]

# 2. BASELINES (Trend Filters)
# Used to determine trend direction relative to price
BASELINE_INDICATORS = [
    {"name": "SMA", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "EMA", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "ALMA", "param_ranges": {"period": [50, 200, 25], "sigma": [6], "offset": [0.85]}},
    {"name": "JMA", "param_ranges": {"period": [50, 200, 25], "phase": [0]}},
    {"name": "TEMA", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "DEMA", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "KAMA", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "HullMA", "param_ranges": {"period": [50, 200, 25]}}, # Using alias name if mapped, else check lib
    {"name": "ZLEMA", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "T3", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "VWMA", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "SMMA", "param_ranges": {"period": [50, 200, 25]}},
]

# 3. VOLUME / VOLATILITY (Filters)
# Used to confirm sufficient activity
# Note: Some need specific threshold logic (e.g., ADX > 25)
VOLUME_INDICATORS = [
    {"name": "ATR", "signal_type": "threshold", "threshold": 0.0001, "param_ranges": {"period": [14]}}, # minimal threshold just to exist
    {"name": "ADX", "signal_type": "threshold", "threshold": 25, "param_ranges": {"period": [14]}},
    {"name": "WAE", "signal_type": "threshold", "threshold": 0, "param_ranges": {"sensitivity": [150]}}, # Explosion > DeadZone
    {"name": "WaddahAttarExplosion", "signal_type": "threshold", "threshold": 0, "param_ranges": {"sensitivity": [150]}},
    {"name": "OBV", "signal_type": "threshold", "threshold": 0, "param_ranges": {}}, # Often checked for slope not val
    {"name": "BBWidth", "signal_type": "threshold", "threshold": 0, "param_ranges": {"period": [20]}},
    {"name": "KeltnerWidth", "signal_type": "threshold", "threshold": 0, "param_ranges": {"period": [20]}},
    {"name": "DonchianWidth", "signal_type": "threshold", "threshold": 0, "param_ranges": {"period": [20]}},
    {"name": "ChaikinVolatility", "signal_type": "threshold", "threshold": 0, "param_ranges": {"period": [10]}},
    {"name": "HistoricalVolatility", "signal_type": "threshold", "threshold": 0, "param_ranges": {"period": [20]}},
    # Re-using some oscillation volume indicators as filters if they have magnitude
    {"name": "MFI", "signal_type": "threshold", "threshold": 50, "param_ranges": {"period": [14]}} 
]



# =============================================================================
# SYMBOL MAPPINGS
# =============================================================================
CATEGORY_SYMBOLS = {
    "test": ["CADCHF.sim"],  # Single symbol for quick testing
    "crypto": ["BTCF26.sim"],
    "commodities": ["XAUG26.sim", "XAUJ26.sim", "USOILH26.sim"],
    "indices": ["US500H26.sim", "US100H26.sim", "US30H26.sim"],
    "spot_fx_tier1": [
        "EURUSD", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD", "AUDCAD", 
        "USDSEK", "AUDCHF", "CADCHF", "EURAUD", "EURCAD", "EURCHF", 
        "EURNZD", "EURSEK", "NZDCAD", "NZDCHF"
    ],
    "spot_fx_tier2": [
        "GBPAUD", "GBPCAD", "GBPJPY", "GBPNZD", "GBPUSD", "GBPCHF", 
        "EURGBP", "EURJPY", "AUDJPY", "CADJPY", "CHFJPY", "NZDJPY"
    ], # Common crosses
    # Add other tiers if needed
}

def generate_deep_config(stage: str, category: str, timeframe: str, symbol: str = None) -> str:
    """
    Generates a full 42-indicator config file for the specified stage.
    
    Args:
        stage: 'trigger', 'confirmation', 'baseline', or 'volume'
        category: 'crypto', 'commodities', 'indices', 'spot_fx_tier1', etc.
        timeframe: 'H1', 'H4', 'D1'
        symbol: Optional specific symbol override. If None, uses category defaults.
        
    Returns:
        Path to the generated config file
    """
    
    # Select Indicator Set
    if stage == 'trigger' or stage == 'confirmation':
        selected_indicators = MOMENTUM_INDICATORS
    elif stage == 'baseline':
        selected_indicators = BASELINE_INDICATORS
    elif stage == 'volume':
        selected_indicators = VOLUME_INDICATORS
    else:
        raise ValueError(f"Unknown stage: {stage}")
        
    # Determine Symbols
    if symbol:
        symbols = [symbol]
    else:
        symbols = CATEGORY_SYMBOLS.get(category, [])
        if not symbols:
             # Fallback or error?
             # If category is unknown and no symbol provided, maybe just use empty?
             # But analyzers usually need a symbol.
             # We will try to read from existing config if possible? No, we are replacing it.
             # Assume user passes symbol if category is custom.
             if category == 'spot_fx_tier3':
                 symbols = ["EURNOK", "USDZAR", "USDNOK"]
             elif category == 'spot_fx_tier4':
                 symbols = ["USDMXN"] 
             else:
                 # Default fallback if widely known
                 symbols = ["EURUSD"]
                 
    # Determine config key based on stage
    if stage == 'trigger':
        key = 'indicators'
    elif stage == 'confirmation':
        key = 'confirmations'
    elif stage == 'baseline':
        key = 'baselines'
    elif stage == 'volume':
        key = 'volumes'
    else:
        key = 'indicators'

    # Construct Config
    config = {
        "description": f"Deep Discovery {stage.upper()} - {category} {timeframe}",
        "symbol_settings": {
            "symbols": symbols,
            "timeframe": timeframe,
            "data_count": 500,
            "forward_bars": 14
        },
        "output_file": f"{stage}_analysis_{category}_{timeframe}.json",
        "top_n_per_symbol": 20,
        key: selected_indicators
    }

    # Add dependency configs (Stage 2 needs Stage 1 results, etc.)
    if stage == 'confirmation':
        config['trigger_results_file'] = f"trigger_analysis_{category}_{timeframe}.json"
    elif stage == 'baseline':
        config['confirmation_results_file'] = f"confirmation_analysis_{category}_{timeframe}.json"
    elif stage == 'volume':
        config['baseline_results_file'] = f"baseline_analysis_{category}_{timeframe}.json"
    
    # Output Path
    # Using a deterministic temp path so the main script can finding it
    filename = f"deep_config_{stage}_{category}_{timeframe}.json"
    project_root = Path(__file__).parent.parent
    config_dir = project_root / ".tmp" / "configs"
    config_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = config_dir / filename
    
    with open(file_path, 'w') as f:
        json.dump(config, f, indent=4)
        
    return str(file_path)

if __name__ == "__main__":
    # Test generation
    print(generate_deep_config("trigger", "test", "H1", "EURUSD"))
