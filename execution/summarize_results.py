
import json
import pandas as pd
from pathlib import Path

def main():
    path = Path("DiscoveryEngine/database/nnfx_candidates.json")
    if not path.exists():
        print("No candidates found.")
        return

    with open(path, "r") as f:
        data = json.load(f)

    if not data:
        print("Database is empty.")
        return

    df = pd.DataFrame(data)
    
    # Extract metrics
    df['win_rate'] = df['metrics'].apply(lambda x: x['is_metrics']['win_rate'])
    df['profit'] = df['metrics'].apply(lambda x: x['is_metrics']['total_profit'])
    df['robustness'] = df['metrics'].apply(lambda x: x['robustness_score'])
    
    print(f"\nTotal Candidates Found: {len(df)}")
    
    print("\n--- Summary by Timeframe ---")
    summary = df.groupby('timeframe').agg({
        'symbol': 'nunique',
        'win_rate': 'mean',
        'profit': 'mean',
        'robustness': 'mean',
        'trigger': 'count'
    }).rename(columns={'trigger': 'strategies_found', 'symbol': 'pairs_covered'})
    
    summary['win_rate'] = summary['win_rate'].apply(lambda x: f"{x:.1%}")
    summary['profit'] = summary['profit'].apply(lambda x: f"{x:.5f}")
    summary['robustness'] = summary['robustness'].apply(lambda x: f"{x:.2f}")
    
    print(summary)

    print("\n--- Pairs Completed (>=1 strategy) ---")
    for tf, group in df.groupby('timeframe'):
        pairs = sorted(group['symbol'].unique())
        print(f"{tf}: {len(pairs)}/28 pairs ({', '.join(pairs[:5])}...)")

if __name__ == "__main__":
    main()
