"""
Convert Discovery Results to Strategy Factory Candidates
Supports both Stage 4 volume_analysis format AND final nnfx_candidates format.
"""
import json
from pathlib import Path
from datetime import datetime


def convert_nnfx_candidate_to_strategy(result: dict, timeframe: str) -> dict:
    """Convert a single NNFX candidate to Strategy Factory format"""
    symbol = result['symbol']
    
    # Handle both 'confirm' and 'confirmation' field names
    confirm_key = 'confirmation' if 'confirmation' in result else 'confirm'
    confirm_data = result.get(confirm_key, {})
    
    # Extract metrics (NNFX uses 'metrics', Stage 4 uses 'score')
    metrics = result.get('metrics', {})
    is_metrics = metrics.get('is_metrics', {})
    
    strategy_config = {
        "symbol": symbol,
        "timeframe": timeframe,
        "trigger": {
            "name": result['trigger']['name'],
            "params": result['trigger']['params'],
            "signal_type": result['trigger'].get('signal_type', 'cross_zero')
        },
        "confirmation": {
            "name": confirm_data.get('name', 'Unknown'),
            "params": confirm_data.get('params', {}),
            "signal_type": confirm_data.get('signal_type', 'threshold'),
            "threshold": confirm_data.get('threshold', 0.0)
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
        "exit": None,  # Exit to be optimized by Strategy Factory
        "risk": {
            "atr_period": 14,
            "atr_multiplier_sl": 1.5,
            "atr_multiplier_tp": 1.0,
            "max_hold_candles": 50
        },
        "discovery_bars_tested": result.get('bars_tested', 0),
        "discovery_score": metrics.get('robustness_score', 0.0),
        "discovery_favorable_rate": is_metrics.get('favorable_rate', is_metrics.get('win_rate', 0.0)),  # Use new name, fallback to old
        "discovery_signals": is_metrics.get('total_trades', 0),  # This is backtest trades, not discovery signals
        "discovery_pf": is_metrics.get('profit_factor', 0.0),
        "discovery_timestamp": result.get('timestamp', datetime.now().isoformat())
    }

    return strategy_config


def convert_stage4_to_strategy(result: dict, timeframe: str) -> dict:
    """Convert a single Stage 4 result to Strategy Factory format"""
    symbol = result['symbol']
    score = result.get('score', {})
    
    # Map Discovery format to Strategy Factory format
    strategy_config = {
        "symbol": symbol,
        "timeframe": timeframe,
        "trigger": {
            "name": result['trigger']['name'],
            "params": result['trigger']['params'],
            "signal_type": result['trigger'].get('signal_type', 'cross_zero')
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
        "exit": None,  # Exit to be optimized by Strategy Factory
        "risk": {
            "atr_period": 14,
            "atr_multiplier_sl": 1.5,
            "atr_multiplier_tp": 1.0,
            "max_hold_candles": 50
        },
        "discovery_bars_tested": result.get('bars_tested', 0),
        "discovery_score": score.get('average_score', 0.0),
        "discovery_favorable_rate": score.get('favorable_rate', score.get('win_rate', 0.0)),  # Use new name, fallback to old
        "discovery_signals": score.get('signal_count', 0),  # Correctly named now
        "discovery_pf": score.get('profit_factor', 0.0), # If present in stage 4
        "discovery_timestamp": result.get('timestamp', datetime.now().isoformat())
    }

    return strategy_config


def convert_nnfx_candidates(input_file: str, output_file: str, timeframe: str, top_n: int = 50):
    """Convert NNFX candidates to Strategy Factory format, keeping top N per symbol"""
    with open(input_file, 'r') as f:
        candidates = json.load(f)
    
    print(f"Loaded {len(candidates)} candidates from {input_file}")
    
    # Sort by robustness_score and win_rate, filter best per symbol
    best_per_symbol = {}
    for r in candidates:
        sym = r['symbol']
        metrics = r.get('metrics', {})
        is_metrics = metrics.get('is_metrics', {})
        
        # Score = robustness * favorable_rate (higher is better)
        favorable_rate = is_metrics.get('favorable_rate', is_metrics.get('win_rate', 0))  # Use new name, fallback to old
        score = metrics.get('robustness_score', 0) * favorable_rate
        
        if sym not in best_per_symbol:
            best_per_symbol[sym] = []
        
        best_per_symbol[sym].append((score, r))
    
    # Keep top candidates per symbol
    strategies = []
    for symbol, scored_results in best_per_symbol.items():
        # Sort by score descending
        scored_results.sort(key=lambda x: x[0], reverse=True)
        
        # Take top N per symbol (or fewer if not enough)
        limit = min(top_n, len(scored_results))
        for score, result in scored_results[:limit]:
            strategy = convert_nnfx_candidate_to_strategy(result, timeframe)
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
    
    print(f"Converted {len(strategies)} strategies ({len(best_per_symbol)} symbols) to {output_file}")
    return strategies


def convert_stage4(input_file: str, output_file: str, timeframe: str):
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
    parser = argparse.ArgumentParser(description="Convert Discovery to Strategy Factory")
    parser.add_argument('--timeframe', type=str, required=True, help='H1, H4, or D1')
    parser.add_argument('--source', type=str, default='nnfx', choices=['nnfx', 'stage4'], 
                        help='Source format: nnfx (nnfx_candidates) or stage4 (volume_analysis)')
    parser.add_argument('--top-n', type=int, default=5, help='Top N strategies per symbol (nnfx only)')
    parser.add_argument('--input', type=str, default=None, help='Specific input file path')
    parser.add_argument('--output', type=str, default=None, help='Specific output file path')
    args = parser.parse_args()
    
    tf = args.timeframe
    base_path = Path(__file__).parent.parent
    
    if args.input:
        input_file = Path(args.input)
    elif args.source == 'nnfx':
        input_file = base_path / "DiscoveryEngine" / "database" / f"nnfx_candidates_{tf}.json"
    else:
        input_file = base_path / "DiscoveryEngine" / "database" / f"volume_analysis_{tf}.json"

    if args.output:
        output_file = Path(args.output)
    else:
        output_file = base_path / "StrategyFactory" / "candidates" / f"discovery_candidates_{tf}.json"

    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    if args.source == 'nnfx':
        convert_nnfx_candidates(str(input_file), str(output_file), tf, args.top_n)
    else:
        convert_stage4(str(input_file), str(output_file), tf)
