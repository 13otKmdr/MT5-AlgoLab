# Environment Switching Workflow

Switch symbol configuration between Local MT5 (no suffix) and FTMO VPS (.sim suffix).

## Quick Reference

| Environment | Symbol Suffix | Example | Use Case |
|-------------|---------------|---------|----------|
| `local` | (none) | `EURUSD` | Local development MT5 |
| `ftmo_vps` | `.sim` | `EURUSD.sim` | FTMO VPS production |

## Commands

### Check Current Environment
```bash
python execution/switch_environment.py --status
```

### Switch to Local (No Suffix)
```bash
python execution/switch_environment.py --env local
```

### Switch to FTMO VPS (.sim Suffix)
```bash
python execution/switch_environment.py --env ftmo_vps
```

### Interactive Mode
```bash
python execution/switch_environment.py
```

### Verify Symbols in MT5
```bash
python execution/switch_environment.py --verify
```

## How It Works

1. **Configuration File**: `execution/env_config.json` stores the current environment setting
2. **Symbol Config**: `execution/symbol_config.py` reads from the config file
3. **All Scripts**: Any script using `get_symbol()` or `get_symbols()` automatically uses the correct suffix

## Workflow: Switching from Local to VPS

1. **Before deploying to VPS:**
   ```bash
   # Verify current environment
   python execution/switch_environment.py --status

   # Switch to FTMO VPS
   python execution/switch_environment.py --env ftmo_vps

   # Verify symbols work
   python execution/switch_environment.py --verify
   ```

2. **On VPS (FTMO):** The config file will have `ftmo_vps` set, so all symbols get `.sim` suffix automatically.

3. **Returning to local development:**
   ```bash
   python execution/switch_environment.py --env local
   ```

## Workflow: Switching from VPS to Local

```bash
# Check current state
python execution/switch_environment.py --status

# Switch back to local
python execution/switch_environment.py --env local

# Verify
python execution/symbol_config.py
```

## Integration with Existing Scripts

All scripts that use `symbol_config.py` will automatically respect the current environment:

```python
from execution.symbol_config import get_symbol, get_symbols, get_current_env_name

# Check environment
print(f"Running in: {get_current_env_name()}")

# Get symbols with correct suffix
symbol = get_symbol("EURUSD")  # Returns "EURUSD" or "EURUSD.sim"
symbols = get_symbols(["EURUSD", "GBPUSD", "BTCF26"])
```

## Configuration File Structure

`execution/env_config.json`:
```json
{
    "current_environment": "local",
    "environments": {
        "local": {
            "name": "Local Development",
            "description": "Local MT5 instance without symbol suffix",
            "symbol_suffix": "",
            "mt5_terminal": "default"
        },
        "ftmo_vps": {
            "name": "FTMO VPS",
            "description": "FTMO MT5 instance with .sim suffix",
            "symbol_suffix": ".sim",
            "mt5_terminal": "FTMO"
        }
    }
}
```

## Adding Custom Environments

Edit `env_config.json` to add additional environments if needed:

```json
{
    "current_environment": "local",
    "environments": {
        "local": { ... },
        "ftmo_vps": { ... },
        "demo_broker": {
            "name": "Demo Broker",
            "description": "Demo account with .demo suffix",
            "symbol_suffix": ".demo",
            "mt5_terminal": "DemoBroker"
        }
    }
}
```

Then update `switch_environment.py` to include the new choice in the `--env` argument.

## Troubleshooting

### Symbols Not Found After Switching
- Ensure MT5 terminal is running
- Verify the correct MT5 instance is connected
- Run `python execution/switch_environment.py --verify`

### Config Not Updating
- Clear the cache: In Python, call `from execution.symbol_config import clear_config_cache; clear_config_cache()`
- Or restart your Python session

### Backwards Compatibility
The system falls back to the `FTMO_ENV` environment variable if `env_config.json` is missing:
- `FTMO_ENV=production` → `.sim` suffix
- `FTMO_ENV=development` (or unset) → no suffix
