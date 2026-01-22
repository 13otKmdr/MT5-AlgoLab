"""
Merge Strategy Factory Results
Combines H1/H4/D1 result files into a single report.
"""
import json
from pathlib import Path

def main():
    reports_dir = Path(__file__).parent.parent / "StrategyFactory" / "reports"
    
    source_files = [
        reports_dir / "results_H1.json",
        reports_dir / "results_H4.json",
        reports_dir / "results_D1.json",
    ]
    
    all_results = {}
    
    for src in source_files:
        if src.exists():
            tf = src.stem.replace("results_", "")
            with open(src, 'r') as f:
                data = json.load(f)
                all_results[tf] = data
                print(f"Loaded {len(data)} results from {src.name}")
        else:
            print(f"Not found: {src.name}")
    
    if not all_results:
        print("No results to merge.")
        return
        
    # Generate merged report
    merged_report = reports_dir / "optimized_portfolios_report.md"
    
    with open(merged_report, 'w') as f:
        f.write("# Optimized Portfolio Performance Report (Merged)\n\n")
        
        grand_profit = 0
        grand_trades = 0
        
        for tf, results in all_results.items():
            if not results: continue
            
            total_profit = sum(r['metrics']['total_profit'] for r in results)
            total_trades = sum(r['metrics']['total_trades'] for r in results)
            avg_wr = sum(r['metrics']['win_rate'] for r in results) / len(results)
            
            grand_profit += total_profit
            grand_trades += total_trades
            
            f.write(f"## {tf} Portfolio\n")
            f.write(f"**Total Strategies:** {len(results)}\n\n")
            f.write(f"**Aggregate Performance:**\n")
            f.write(f"- Total Profit: ${total_profit:.2f}\n")
            f.write(f"- Total Trades: {total_trades}\n")
            f.write(f"- Avg Win Rate: {avg_wr:.1%}\n\n")
            
            f.write("| Symbol | Strategy | Profit | Win Rate | Sharpe |\n")
            f.write("|--------|----------|--------|----------|--------|\n")
            
            for r in results:
                m = r['metrics']
                s_name = r['strategy_name'].replace("DynamicNNFX_", "")
                f.write(f"| {r['symbol']} | {s_name} | ${m['total_profit']:.2f} | {m['win_rate']:.1%} | {m['sharpe_ratio']:.2f} |\n")
            
            f.write("\n---\n\n")
        
        f.write(f"## Grand Total\n")
        f.write(f"- **Combined Profit:** ${grand_profit:.2f}\n")
        f.write(f"- **Combined Trades:** {grand_trades}\n")
    
    print(f"\nMerged report saved to: {merged_report}")


if __name__ == "__main__":
    main()
