"""
Convert Stage 4 Discovery Results to Strategy Factory Candidates
Transforms volume_analysis JSON files into Strategy Factory config format.
"""
import json
from pathlib import Path
from datetime import datetime

def convert_stage4_to_strategy(result: dict, timeframe: str) -> dict:
    """Convert a single Stage 4 result to Strategy Factory format"""
    symbol = result['symbol']
    
    # Map Discovery format to Strategy Factory format
    strategy_config = {
        "symbol": symbol,
        "timeframe": timeframe,
        "trigger": {
            "name": result['trigger']['name'],
            "params": result['trigger']['params'],
            "signal_type": "cross_zero"  # Default for triggers
        },
        "confirmation": {
            "name": result['confirmation']['name'],
            "params": result['confirmation']['params'],
            "signal_type": result['confirmation'].get('config', {}).get('signal_type', 'threshold'),
            "threshold": result['confirmation'].get('config', {}).get('threshold', 0.0)
        },
        "baseline": {
            "name": result['baseline']['name'],
            "params": result['baseline']['params']
        },
        "volume": {
            "name": result['volume']['name'],
            "params": result['volume']['params'],
            "signal_type": "threshold",
            "threshold": result['volume'].get('threshold', 0.0)
        },
        "exit": {
            "name": "TRIX",  # Default exit - will be tested in Strategy Factory
            "params": {"period": 9},
            "signal_type": "cross_zero"
        },
        "risk": {
            "atr_period": 14,
            "atr_multiplier_sl": 1.5,
            "atr_multiplier_tp": 1.0,
            "max_hold_candles": 50
        },
        "discovery_score": result['score']['average_score'],
        "discovery_win_rate": result['score']['win_rate'],
        "discovery_timestamp": result['timestamp']
    }
    
    return strategy_config


def convert_all(input_file: str, output_file: str, timeframe: str):
    """Convert all Stage 4 results to Strategy Factory format"""
    with open(input_file, 'r') as f:
        stage4_results = json.load(f)
    
    # Keep only best per symbol
    best_per_symbol = {}
    for r in stage4_results:
        sym = r['symbol']
        if sym not in best_per_symbol or r['score']['average_score'] > best_per_symbol[sym]['score']['average_score']:
            best_per_symbol[sym] = r
    
    # Convert
    strategies = []
    for symbol, result in best_per_symbol.items():
        strategy = convert_stage4_to_strategy(result, timeframe)
        strategies.append(strategy)
    
    # Save
    output = {
        "generated": datetime.now().isoformat(),
        "source": str(input_file),
        "timeframe": timeframe,
        "count": len(strategies),
        "strategies": strategies
    }
    
    with open(output_file, 'w') as f:
        json.dump(output, f, indent=2, default=str)
    
    print(f"Converted {len(strategies)} strategies to {output_file}")
    return strategies


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Convert Stage 4 to Strategy Factory")
    parser.add_argument('--timeframe', type=str, required=True, help='H1, H4, or D1')
    args = parser.parse_args()
    
    tf = args.timeframe
    base_path = Path(__file__).parent.parent
    
    input_file = base_path / "DiscoveryEngine" / "database" / f"volume_analysis_{tf}.json"
    output_file = base_path / "StrategyFactory" / "candidates" / f"discovery_candidates_{tf}.json"
    
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    convert_all(str(input_file), str(output_file), tf)
