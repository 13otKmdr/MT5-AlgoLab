---
name: switch-environment
description: Switch MT5 symbol environment between Local and FTMO VPS
---

# Switch Environment Skill

Interactive workflow for switching MT5 symbol environment between Local (no suffix) and FTMO VPS (.sim suffix).

## Quick Commands

### Show Current Status
```powershell
python execution/switch_environment.py --status
```

### Switch to Local
```powershell
python execution/switch_environment.py --env local
```

### Switch to FTMO VPS
```powershell
python execution/switch_environment.py --env ftmo_vps
```

### Verify Configuration
```powershell
python execution/symbol_config.py
```

## Environment Reference

| Environment | Suffix | Example |
|-------------|--------|---------|
| `local` | (none) | `EURUSD` |
| `ftmo_vps` | `.sim` | `EURUSD.sim` |

## When to Switch

### Before Deploying to VPS
```powershell
python execution/switch_environment.py --status
python execution/switch_environment.py --env ftmo_vps
python execution/switch_environment.py --verify
```

### Returning to Local Development
```powershell
python execution/switch_environment.py --env local
```

## Troubleshooting

- **Symbols not found**: Ensure MT5 terminal is running
- **Wrong suffix**: Run `--status` to check current environment
- **Cache issues**: Restart Python session or clear config cache
