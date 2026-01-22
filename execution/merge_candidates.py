"""
Merge Candidates from Parallel Discovery Runs
Combines H1/H4/D1 candidate files into a single unified database.
"""
import json
from pathlib import Path

def main():
    database_dir = Path(__file__).parent.parent / "DiscoveryEngine" / "database"
    
    # Source files from parallel runs
    source_files = [
        database_dir / "nnfx_candidates_H1.json",
        database_dir / "nnfx_candidates_H4.json",
        database_dir / "nnfx_candidates_D1.json",
    ]
    
    # Output merged file
    output_file = database_dir / "nnfx_candidates.json"
    
    all_candidates = []
    
    for src in source_files:
        if src.exists():
            try:
                with open(src, 'r') as f:
                    data = json.load(f)
                    all_candidates.extend(data)
                    print(f"Loaded {len(data)} candidates from {src.name}")
            except json.JSONDecodeError as e:
                print(f"Error reading {src.name}: {e}")
        else:
            print(f"File not found: {src.name}")
    
    # Remove duplicates based on symbol+timeframe+trigger+confirm
    seen = set()
    unique_candidates = []
    for c in all_candidates:
        key = f"{c['symbol']}_{c['timeframe']}_{c['trigger']['name']}_{c['confirm']['name']}"
        if key not in seen:
            seen.add(key)
            unique_candidates.append(c)
    
    print(f"\nTotal unique candidates: {len(unique_candidates)}")
    
    # Save merged file
    with open(output_file, 'w') as f:
        json.dump(unique_candidates, f, indent=2, default=str)
    
    print(f"Merged candidates saved to: {output_file}")

if __name__ == "__main__":
    main()
