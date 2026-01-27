
import json
import glob
import os
from pathlib import Path

def print_results(file_path):
    path = Path(file_path)
    if not path.exists():
        print(f"File not found: {file_path}")
        return

    print(f"\n{'='*80}")
    print(f"RESULTS: {path.name}")
    print(f"{'='*80}")
    
    try:
        with open(path, 'r') as f:
            data = json.load(f)
            
        results = data.get('results', [])
        
        if not results:
            print("No passing strategies found.")
            return

        # Header
        print(f"{'Symbol':<12} | {'Trigger':<10} | {'Conf':<10} | {'Trades':<6} | {'Win%':<6} | {'PF':<5} | {'Pips':<10} | {'Sharpe':<6}")
        print(f"{'-'*12}-+-{'-'*10}-+-{'-'*10}-+-{'-'*6}-+-{'-'*6}-+-{'-'*5}-+-{'-'*10}-+-{'-'*6}")

        for res in results:
            symbol = res.get('symbol', 'N/A')
            trigger = res.get('trigger', 'N/A')
            conf = res.get('confirmation', 'N/A')
            trades = res.get('trades', 0)
            win_rate = res.get('win_rate', 0) * 100
            pf = res.get('profit_factor', 0)
            pips = res.get('total_pips', 0)
            sharpe = res.get('sharpe_ratio', 0)
            
            print(f"{symbol:<12} | {trigger:<10} | {conf:<10} | {trades:<6} | {win_rate:5.1f}% | {pf:5.2f} | {pips:10.1f} | {sharpe:5.2f}")

    except Exception as e:
        print(f"Error reading {file_path}: {e}")

if __name__ == "__main__":
    # Find all commodities result files
    files = glob.glob("StrategyFactory/reports/backtest_results_commodities_*.json")
    files.sort()
    
    for f in files:
        print_results(f)
