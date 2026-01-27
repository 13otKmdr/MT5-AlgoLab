"""
Report Discovery & Strategy Factory Metrics
Aggregates and reports key metrics from Discovery Engine and Strategy Factory stages.

Usage:
    python execution/report_discovery_metrics.py --category crypto --timeframe H1
    python execution/report_discovery_metrics.py --category commodities --timeframe H4
"""
import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Dict, List, Optional
import pandas as pd

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(message)s'  # Simplified format for reporting
)
logger = logging.getLogger("MetricsReporter")

PROJECT_ROOT = Path(__file__).parent.parent

def load_json(filepath: Path) -> Optional[List[Dict]]:
    """Load JSON data safely."""
    if not filepath.exists():
        return None
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading {filepath}: {e}")
        return None

def analyze_discovery_candidates(data) -> Dict:
    """Analyze Discovery Engine candidates JSON."""
    if not data:
        return {}
    
    # Handle list vs dict structure
    strategies = []
    if isinstance(data, list):
        strategies = data
    elif isinstance(data, dict):
        strategies = data.get('strategies', [])
        if not strategies and 'count' in data: # possibly empty results but structure exists
            strategies = []
            
    if not strategies:
        return {"count": 0}

    # Flatten score if present in each strategy (from volume_analysis format)
    processed_strategies = []
    for s in strategies:
        item = s.copy()
        if 'score' in item and isinstance(item['score'], dict):
            for k, v in item['score'].items():
                item[f'score_{k}'] = v
        processed_strategies.append(item)

    df = pd.DataFrame(processed_strategies)
    
    # Discovery Engine Metrics
    total_strategies = len(df)
    
    # Mapping columns based on source format
    # discovery_candidates format uses 'discovery_win_rate', 'discovery_score', 'discovery_trades', 'discovery_pf'
    # volume_analysis format uses 'score_win_rate', 'score_average_score', 'score_signal_count'
    
    win_rate_col = 'discovery_win_rate' if 'discovery_win_rate' in df.columns else 'score_win_rate'
    score_col = 'discovery_score' if 'discovery_score' in df.columns else 'score_average_score'
    trades_col = 'discovery_trades' if 'discovery_trades' in df.columns else ('score_signal_count' if 'score_signal_count' in df.columns else None)
    pf_col = 'discovery_pf' if 'discovery_pf' in df.columns else ('score_profit_factor' if 'score_profit_factor' in df.columns else None)

    avg_trades = df[trades_col].mean() if trades_col and trades_col in df.columns else 0
    avg_win_rate = df[win_rate_col].mean() if win_rate_col and win_rate_col in df.columns else 0
    avg_score = df[score_col].mean() if score_col and score_col in df.columns else 0
    
    profitable_count = len(df[df[pf_col] > 1.0]) if pf_col and pf_col in df.columns else 0

    return {
        "count": total_strategies,
        "avg_trades": avg_trades,
        "avg_win_rate": avg_win_rate,
        "avg_score": avg_score,
        "profitable_strategies": profitable_count
    }

def analyze_backtest_results(data) -> Dict:
    """Analyze Strategy Factory backtest results JSON."""
    if not data:
        return {}
        
    results = []
    if isinstance(data, list):
        results = data
    elif isinstance(data, dict):
        results = data.get('results', [])
    
    if not results:
        # If we have total_strategies/passed in the dict, we can still report those
        if isinstance(data, dict) and 'total_strategies' in data:
             return {
                "total_runs": data.get('total_strategies', 0),
                "passed": data.get('strategies_passed', 0),
                "failed": data.get('total_strategies', 0) - data.get('strategies_passed', 0),
                "avg_bars_tested": 0
            }
        return {}
        
    df = pd.DataFrame(results)
    
    total_runs = len(df)
    passed = 0
    failed = 0
    bars_tested = 0
    
    if 'status' in df.columns:
        passed = len(df[df['status'] == 'passed'])
        failed = len(df[df['status'] == 'failed'])
    else:
        # Check for profit factor or other passing criteria if status missing
        if 'profit_factor' in df.columns:
            passed = len(df[df['profit_factor'] > 1.0])
            failed = total_runs - passed
        else:
            passed = total_runs
    
    if 'bars' in df.columns:
        bars_tested = df['bars'].mean()
    
    return {
        "total_runs": total_runs,
        "passed": passed,
        "failed": failed,
        "avg_bars_tested": bars_tested
    }

def print_report(category: str, timeframe: str, discovery_metrics: Dict, factory_metrics: Dict, discovery_file: Path, factory_file: Path):
    """Print the final formatted report."""
    print("="*60)
    print(f"REPORT: {category.upper()} - {timeframe if timeframe else 'ALL TIMEFRAMES'}")
    print("="*60)
    
    print(f"\n[Discovery Engine Candidates]")
    if discovery_metrics:
        print(f"  Source: {discovery_file.name}")
        print(f"  Total Candidates Found: {discovery_metrics.get('count', 0)}")
        print(f"  Profitable Candidates:  {discovery_metrics.get('profitable_strategies', 0)}")
        print(f"  Average Trade Count:    {discovery_metrics.get('avg_trades', 0):.1f}")
        print(f"  Average Win Rate:       {discovery_metrics.get('avg_win_rate', 0):.2%}")
        print(f"  Average Score (Edge):   {discovery_metrics.get('avg_score', 0):.2f}")
    else:
        print(f"  No discovery candidates found or file missing.")

    print(f"\n[Strategy Factory Results]")
    if factory_metrics:
        print(f"  Source: {factory_file.name}")
        print(f"  Strategies Processed:   {factory_metrics.get('total_runs', 0)}")
        # If we have logic for pass/fail
        if factory_metrics.get('failed', 0) > 0 or factory_metrics.get('passed', 0) > 0:
            print(f"  Passed Validation:      {factory_metrics.get('passed', 0)}")
            print(f"  Failed Validation:      {factory_metrics.get('failed', 0)}")
        
        if factory_metrics.get('avg_bars_tested', 0) > 0:
            print(f"  Avg Bars Tested:        {factory_metrics.get('avg_bars_tested', 0):.0f}")
    else:
        print(f"  No Strategy Factory backtest results found.")
        
    print(f"\n[Global & Individual Analysis]")
    # "for global timeframe and individual symbols i want to know profit factor, sharp ratio, win rate, and number of trades."
    # This implies listing the best performers or aggregations per symbol if possible.
    
    # We can assume the Discovery Candidates JSON contains the per-symbol data we want to list.
    if discovery_metrics and 'count' in discovery_metrics and discovery_metrics['count'] > 0:
        data = load_json(discovery_file)
        if data:
            strategies = []
            if isinstance(data, list):
                strategies = data
            elif isinstance(data, dict):
                strategies = data.get('strategies', [])
            
            if strategies:
                df = pd.DataFrame(strategies)
                
                # Check for available columns and map them
                # discovery_candidates format: 'symbol', 'discovery_win_rate', 'discovery_score', 'total_trades' (maybe missing)
                # volume_analysis format: 'symbol', 'score' (dict)
                
                # If 'score' is a dict, flatten it for the symbol view as well
                if 'score' in df.columns and any(isinstance(x, dict) for x in df['score'] if x is not None):
                    df_scores = pd.json_normalize(df['score'])
                    df = pd.concat([df.drop(columns=['score']), df_scores], axis=1)

                print(f"  {'Symbol':<15} | {'Trades':<8} | {'Win Rate':<10} | {'PF':<8} | {'Score/Edge':<8}")
                print(f"  {'-'*15}-|-{'-'*8}-|-{'-'*10}-|-{'-'*8}-|-{'-'*10}")
                
                # Attempt to map columns
                wr_col = 'discovery_win_rate' if 'discovery_win_rate' in df.columns else 'win_rate'
                sc_col = 'discovery_score' if 'discovery_score' in df.columns else 'average_score'
                tr_col = 'discovery_trades' if 'discovery_trades' in df.columns else ('score_signal_count' if 'score_signal_count' in df.columns else 'signal_count')
                pf_col = 'discovery_pf' if 'discovery_pf' in df.columns else ('score_profit_factor' if 'score_profit_factor' in df.columns else 'profit_factor')

                # Sort and represent per symbol
                sort_col = pf_col if pf_col and pf_col in df.columns else sc_col
                if sort_col in df.columns:
                    df_sorted = df.sort_values(by=['symbol', sort_col], ascending=[True, False])
                    rows = df_sorted.drop_duplicates(subset=['symbol'])
                    
                    for _, row in rows.iterrows():
                        trades = f"{row[tr_col]:.0f}" if tr_col and tr_col in row and not pd.isna(row[tr_col]) else "N/A"
                        wr = f"{row[wr_col]:.2%}" if wr_col in row and not pd.isna(row[wr_col]) else "N/A"
                        pf = f"{row[pf_col]:.2f}" if pf_col and pf_col in row and not pd.isna(row[pf_col]) else "N/A"
                        score = f"{row[sc_col]:.2f}" if sc_col in row and not pd.isna(row[sc_col]) else "N/A"
                        print(f"  {row['symbol']:<15} | {trades:<8} | {wr:<10} | {pf:<8} | {score:<10}")
                else:
                    print("  Detailed metrics (PF/Score) not found in results.")

    print("="*60 + "\n")

def main():
    parser = argparse.ArgumentParser(description="Report Discovery Metrics")
    parser.add_argument('--category', type=str, help="Asset Category")
    parser.add_argument('--timeframe', type=str, default="H1", help="Timeframe (H1, H4, D1)")
    parser.add_argument('--file', type=str, help="Direct path to discovery results JSON")
    
    args = parser.parse_args()
    
    category = args.category
    timeframe = args.timeframe
    direct_file = args.file
    
    candidate_file = None
    factory_file = None
    
    if direct_file:
        candidate_file = Path(direct_file)
        # Try to infer factory file if possible, or just skip it
        # For deep discovery or raw runs, factory file might not exist in standard location
        if category:
             factory_file = PROJECT_ROOT / "StrategyFactory" / "reports" / f"backtest_results_{category}_{timeframe}.json"
    elif category:
        # Define File Paths
        # 1. Discovery Candidates
        # Ideally located in StrategyFactory/candidates after conversion
        candidate_file = PROJECT_ROOT / "StrategyFactory" / "candidates" / f"discovery_candidates_{category}_{timeframe}.json"
        if not candidate_file.exists():
             # Fallback to output/ or database/ if not yet converted (e.g. if Factory was skipped)
             # Using database/volume_analysis... based on prior knowledge of pipeline
             candidate_file = PROJECT_ROOT / "DiscoveryEngine" / "database" / f"volume_analysis_{category}_{timeframe}.json"
             
        # 2. Strategy Factory Results
        # StrategyFactory/reports/backtest_results_{category}_{timeframe}.json
        factory_file = PROJECT_ROOT / "StrategyFactory" / "reports" / f"backtest_results_{category}_{timeframe}.json"
    else:
        logger.error("Must provide --category or --file")
        return

    # Load Data
    discovery_data = load_json(candidate_file) if candidate_file else None
    factory_data = load_json(factory_file) if factory_file else None
    
    # Analyze
    discovery_metrics = analyze_discovery_candidates(discovery_data)
    factory_metrics = analyze_backtest_results(factory_data)
    
    # Report
    print_report(category if category else "Custom File", timeframe, discovery_metrics, factory_metrics, candidate_file if candidate_file else Path("Unknown"), factory_file if factory_file else Path("None"))

if __name__ == "__main__":
    main()
