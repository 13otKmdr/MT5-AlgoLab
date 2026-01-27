---
name: setup-environment
description: Setup the Python environment for Discovery Engine
---

# Setup Environment Skill

Use this skill to set up the Python environment for the Discovery Engine.

## Steps

### 1. Install Python Dependencies

```powershell
pip install -r DiscoveryEngine/requirements.txt
```

### 2. Install Development Dependencies

```powershell
pip install pytest
```

### 3. Verify Installation

```powershell
python DiscoveryEngine/health_check.py --mode data
```

## Required Packages

The `requirements.txt` should include:
- `MetaTrader5` - MT5 Python API
- `pandas` - Data manipulation
- `numpy` - Numerical operations
- `ta` - Technical analysis indicators
- `pytest` - Testing framework

## Verification Checklist

After setup, verify:
- [ ] MT5 terminal is running
- [ ] Python can connect to MT5
- [ ] Price data can be retrieved
- [ ] Indicators can be calculated
