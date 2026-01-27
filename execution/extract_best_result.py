import json
import argparse
from pathlib import Path
from datetime import datetime

def show_results(file_pattern):
    base_dir = Path("DiscoveryEngine/database")
    files = list(base_dir.glob(file_pattern))
    
    print(f"Found {len(files)} files matching '{file_pattern}'")
    
    for f_path in sorted(files, key=lambda x: x.stat().st_mtime, reverse=True):
        print(f"\nFile: {f_path.name}")
        try:
            with open(f_path, 'r') as f:
                data = json.load(f)
            
            if not data:
                print("  No results in file.")
                continue
                
            # Sort just in case
            if isinstance(data, list):
                 # Try to sort by average_score if present
                 data.sort(key=lambda x: x.get('score', {}).get('average_score', 0), reverse=True)
                 
                 print(f"  Total Strategies Found: {len(data)}")
                 
                 # Show top 3
                 for i in range(min(3, len(data))):
                     res = data[i]
                     score = res.get('score', {})
                     trig = res.get('trigger', {})
                     conf = res.get('confirmation', {})
                     base = res.get('baseline', {})
                     vol = res.get('volume', {})
                     
                     print(f"  #{i+1}: Score: {score.get('average_score',0):.3f} | WinRate: {score.get('win_rate',0):.1%}")
                     print(f"      Symbol: {res.get('symbol')}")
                     print(f"      Trigger: {trig.get('name')} {trig.get('params')}")
                     print(f"      Conf:    {conf.get('name')} {conf.get('params')}")
                     print(f"      Base:    {base.get('name')} {base.get('params')}")
                     print(f"      Vol:     {vol.get('name')} {vol.get('params')}")
            else:
                print("  Unexpected format (not a list)")
                
        except Exception as e:
            print(f"  Error reading file: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('pattern', type=str)
    args = parser.parse_args()
    show_results(args.pattern)
