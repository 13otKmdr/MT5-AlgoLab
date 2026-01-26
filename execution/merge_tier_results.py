
"""
Merge Tier Results
Merges split tier results (volume_analysis_*) into the master candidate file for a specific timeframe.
"""
import json
import os
import argparse
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Merge tier results into master candidates")
    parser.add_argument("--timeframe", type=str, required=True, help="Timeframe to merge (e.g., H1, H4, D1)")
    args = parser.parse_args()

    timeframe = args.timeframe
    database_dir = Path(__file__).parent.parent / "DiscoveryEngine" / "database"
    
    # Define output file
    target_file = database_dir / f"nnfx_candidates_{timeframe}.json"
    
    # Find all matching tier files for the timeframe
    # Pattern: volume_analysis_*_{timeframe}.json
    # We specifically look for spot_fx_tier* based on user context, but general volume_analysis is better if consistent
    
    candidates = []
    processed_files = []

    # Iterate over files in database directory
    for filename in os.listdir(database_dir):
        if filename.startswith("volume_analysis_") and filename.endswith(f"_{timeframe}.json"):
            # Exclude the master volume analysis if it exists to avoid self-referencing if naming overlaps
            # But the tiers are named like 'volume_analysis_spot_fx_tier1_H1.json'
            
            filepath = database_dir / filename
            try:
                with open(filepath, 'r') as f:
                    data = json.load(f)
                    
                # Handle list vs dict structure
                current_candidates = []
                if isinstance(data, list):
                    current_candidates = data
                elif isinstance(data, dict):
                    # Some versions wrap results in 'results' or keys
                    if 'results' in data:
                        current_candidates = data['results']
                    elif 'candidates' in data:
                        current_candidates = data['candidates']
                    else:
                        # Attempt to interpret keys as symbols
                        for key, val in data.items():
                             if isinstance(val, list):
                                 current_candidates.extend(val)
                
                if current_candidates:
                    candidates.extend(current_candidates)
                    processed_files.append(f"{filename} ({len(current_candidates)})")
                    
            except Exception as e:
                print(f"Error processing {filename}: {e}")

    print(f"Found {len(candidates)} candidates from files:")
    for p in processed_files:
        print(f" - {p}")

    if not candidates:
        print("No candidates found to merge.")
        return

    # Deduplicate based on distinct strategy content
    # Dedupe Key: Symbol + Name of Trigger/Confirm/Baseline/Volume/Exit
    unique_candidates = []
    seen = set()
    
    for c in candidates:
        # Construct a unique signature
        try:
            # Handle variable key names
            confirm_part = c.get('confirm', {}) or c.get('confirmation', {})
            confirm_name = confirm_part.get('name', '')
            
            sig_parts = [
                c.get('symbol', ''),
                c.get('timeframe', ''),
                c.get('trigger', {}).get('name', ''),
                confirm_name,
                c.get('baseline', {}).get('name', ''),
                c.get('volume', {}).get('name', ''),
                c.get('exit', {}).get('name', '')
            ]
            signature = "|".join(str(x) for x in sig_parts)
            
            if signature not in seen:
                seen.add(signature)
                unique_candidates.append(c)
        except Exception:
            # If structure is malformed, skip or add blindly. Safest to skip or log.
            continue

    print(f"Saving {len(unique_candidates)} unique candidates to {target_file.name}")
    
    # Write to master file
    with open(target_file, 'w') as f:
        json.dump(unique_candidates, f, indent=2)

if __name__ == "__main__":
    main()
