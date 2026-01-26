"""
Filter and Merge Backtest Results (Tier 1 Re-run)
Merges backtest metrics with original strategy parameters.
"""
import json
from pathlib import Path
from datetime import datetime

def filter_and_merge(candidates_file: str, results_file: str, output_file: str, min_pips: float = 0.0):
    with open(candidates_file, 'r') as f:
        candidates = json.load(f)['strategies']
        
    try:
        with open(results_file, 'r') as f:
            results = json.load(f)['results']
    except FileNotFoundError:
        print(f"Error: Results file {results_file} not found.")
        return

    result_map = {r['symbol']: r for r in results}
    merged_strategies = []
    dropped_count = 0
    
    for strategy in candidates:
        symbol = strategy['symbol']
        if symbol in result_map:
            res = result_map[symbol]
            if res['total_pips'] > min_pips:
                strategy['exit'] = {
                    "name": res['exit'],
                    "params": res['exit_params']
                }
                strategy['backtest_metrics'] = {
                    "total_pips": res['total_pips'],
                    "profit_factor": res['profit_factor'],
                    "win_rate": res['win_rate'],
                    "trades": res['trades'],
                    "sharpe_ratio": res['sharpe_ratio'],
                    "max_drawdown_pct": res['max_drawdown_pct']
                }
                merged_strategies.append(strategy)
            else:
                dropped_count += 1
        else:
            print(f"Warning: No backtest result for {symbol}")
            
    merged_strategies.sort(key=lambda x: x['backtest_metrics']['total_pips'], reverse=True)
    
    output = {
        "generated": datetime.now().isoformat(),
        "source_candidates": candidates_file,
        "source_results": results_file,
        "count": len(merged_strategies),
        "strategies": merged_strategies
    }
    
    with open(output_file, 'w') as f:
        json.dump(output, f, indent=2)
        
    print(f"Merged & Filtered: {len(merged_strategies)} survivors. Dropped: {dropped_count}")

if __name__ == "__main__":
    base_path = Path(__file__).parent.parent
    c = base_path / "StrategyFactory/candidates/spot_fx_tier1_H1.json"
    r = base_path / "StrategyFactory/reports/backtest_results_spot_fx_tier1_H1.json"
    o = base_path / "StrategyFactory/candidates/spot_fx_tier1_H1_filtered.json"
    filter_and_merge(str(c), str(r), str(o))
