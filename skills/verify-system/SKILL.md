---
name: verify-system
description: Verify the integrity of the Discovery Engine (Connectivity & Logic)
---

# Verify System Skill

Use this skill to verify the integrity of the Discovery Engine before running discovery campaigns.

## Quick Verification

### 1. Check System Health (MT5 Connectivity)

```powershell
python DiscoveryEngine/health_check.py --mode connectivity
```

**Expected Output:**
- `MT5 TERMINAL: CONNECTED`

### 2. Run Logic Unit Tests

```powershell
python DiscoveryEngine/run_tests.py
```

**Expected Output:**
- All tests pass (100%)

## Full Verification

For comprehensive verification:

```powershell
python DiscoveryEngine/health_check.py --mode all
```

This checks:
1. MT5 connectivity
2. Price data retrieval
3. Indicator calculation
4. Database write access

## Troubleshooting

| Issue | Solution |
|-------|----------|
| MT5 not connected | Ensure MT5 terminal is running |
| No price data | Check symbol is in Market Watch |
| Test failures | Review logic layer changes |
