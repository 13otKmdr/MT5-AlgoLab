"""
Batch Update Config Symbols
Appends a suffix (e.g., .sim) to all symbols in DiscoveryEngine/config/*.json files.

Usage:
    python execution/update_config_symbols.py --suffix .sim
    python execution/update_config_symbols.py --remove-suffix .sim
"""
import argparse
import json
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def update_configs(suffix: str, remove: bool = False):
    project_root = Path(__file__).parent.parent
    config_dir = project_root / "DiscoveryEngine" / "config"
    
    if not config_dir.exists():
        logger.error(f"Config directory not found: {config_dir}")
        return

    logger.info(f"Scanning configs in {config_dir}...")
    files = list(config_dir.glob("*.json"))
    
    updated_count = 0
    
    for file_path in files:
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            # Check if it has symbol_settings
            if "symbol_settings" not in data or "symbols" not in data["symbol_settings"]:
                continue
                
            symbols = data["symbol_settings"]["symbols"]
            new_symbols = []
            modified = False
            
            for sym in symbols:
                if remove:
                    if sym.endswith(suffix):
                        new_symbols.append(sym[:-len(suffix)])
                        modified = True
                    else:
                        new_symbols.append(sym)
                else:
                    if not sym.endswith(suffix):
                        new_symbols.append(f"{sym}{suffix}")
                        modified = True
                    else:
                        new_symbols.append(sym)
            
            if modified:
                data["symbol_settings"]["symbols"] = new_symbols
                with open(file_path, 'w') as f:
                    json.dump(data, f, indent=4)
                logger.info(f"Updated {file_path.name}")
                updated_count += 1
                
        except json.JSONDecodeError:
            logger.warning(f"Skipping invalid JSON: {file_path.name}")
        except Exception as e:
            logger.error(f"Error processing {file_path.name}: {e}")

    logger.info(f"Done. Updated {updated_count} files.")

def main():
    parser = argparse.ArgumentParser(description="Update config symbols with suffix")
    parser.add_argument("--suffix", required=True, help="Suffix to append (e.g. .sim)")
    parser.add_argument("--remove", action="store_true", help="Remove suffix instead of adding")
    
    args = parser.parse_args()
    
    update_configs(args.suffix, args.remove)

if __name__ == "__main__":
    main()
