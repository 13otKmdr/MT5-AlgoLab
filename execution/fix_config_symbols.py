import json
from pathlib import Path

config_dir = Path("DiscoveryEngine/config")
files = ["mass_discovery_H1.json", "mass_discovery_H4.json", "mass_discovery_D1.json"]

for filename in files:
    path = config_dir / filename
    if not path.exists():
        print(f"File not found: {path}")
        continue
    
    with open(path, 'r') as f:
        data = json.load(f)
    
    # Update symbols
    symbols = data['symbol_settings']['symbols']
    updated_symbols = [s + ".sim" if not s.endswith(".sim") else s for s in symbols]
    data['symbol_settings']['symbols'] = updated_symbols
    
    with open(path, 'w') as f:
        json.dump(data, f, indent=4)
    print(f"Updated {filename}")
