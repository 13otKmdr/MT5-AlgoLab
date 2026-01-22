
import json
import pandas as pd
from pathlib import Path
import sys

def main():
    path = Path("DiscoveryEngine/database/nnfx_candidates.json")
    if not path.exists():
        print("No candidates found.")
        return

    try:
        with open(path, "r") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error reading JSON: {e}")
        print("Attempting to recover partial data...")
        # Simple recovery: Read file, try to find last valid object? 
        # Or just tell user it's busy.
        return

    if not data:
        print("Database is empty.")
        return

    df = pd.DataFrame(data)
    
    # Metrics
    if 'metrics' in df.columns:
        df['win_rate'] = df['metrics'].apply(lambda x: x.get('is_metrics', {}).get('win_rate', 0) if isinstance(x, dict) else 0)
        df['profit'] = df['metrics'].apply(lambda x: x.get('is_metrics', {}).get('total_profit', 0) if isinstance(x, dict) else 0)
        df['robustness'] = df['metrics'].apply(lambda x: x.get('robustness_score', 0) if isinstance(x, dict) else 0)
    
    print(f"\nTotal Candidates: {len(df)}")
    
    print("\n--- Pairs Per Timeframe ---")
    summary = df.groupby('timeframe')['symbol'].nunique()
    print(summary)
    
    print("\n--- Detailed Status ---")
    for tf in ['M5', 'M15', 'M30', 'H1', 'H4', 'D1']:
        if tf in df['timeframe'].values:
            pairs = sorted(df[df['timeframe'] == tf]['symbol'].unique())
            print(f"\n{tf} ({len(pairs)}/28 Pairs):")
            print(f"  {', '.join(pairs)}")
            avg_wr = df[df['timeframe'] == tf]['win_rate'].mean()
            avg_prof = df[df['timeframe'] == tf]['profit'].mean()
            print(f"  Avg WR: {avg_wr:.1%} | Avg Profit: {avg_prof:.5f}")

if __name__ == "__main__":
    main()
