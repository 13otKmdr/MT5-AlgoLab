---
name: environment-switching
description: Switch symbol configuration between Local MT5 and FTMO VPS environments
---

# Environment Switching Skill

Use this skill to switch symbol configuration between Local MT5 (no suffix) and FTMO VPS (.sim suffix).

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

### Verify Symbols in MT5
```bash
python execution/switch_environment.py --verify
```

## How It Works

1. **Configuration File**: `execution/env_config.json` stores the current environment setting
2. **Symbol Config**: `execution/symbol_config.py` reads from the config file
3. **All Scripts**: Any script using `get_symbol()` or `get_symbols()` automatically uses the correct suffix

## Workflow: Switching from Local to VPS

```bash
# Verify current environment
python execution/switch_environment.py --status

# Switch to FTMO VPS
python execution/switch_environment.py --env ftmo_vps

# Verify symbols work
python execution/switch_environment.py --verify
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

## Integration with Scripts

```python
from execution.symbol_config import get_symbol, get_symbols, get_current_env_name

# Check environment
print(f"Running in: {get_current_env_name()}")

# Get symbols with correct suffix
symbol = get_symbol("EURUSD")  # Returns "EURUSD" or "EURUSD.sim"
symbols = get_symbols(["EURUSD", "GBPUSD", "BTCF26"])
```

## Troubleshooting

### Symbols Not Found After Switching
- Ensure MT5 terminal is running
- Verify the correct MT5 instance is connected
- Run `python execution/switch_environment.py --verify`

### Backwards Compatibility
The system falls back to the `FTMO_ENV` environment variable if `env_config.json` is missing:
- `FTMO_ENV=production` -> `.sim` suffix
- `FTMO_ENV=development` (or unset) -> no suffix
