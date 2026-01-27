---
name: stress-test
description: Run strategy stress tests across multiple asset classes
---

# Stress Test Skill

Verify the robustness of a strategy by testing it across a basket of Major Forex pairs, Crosses, Gold, and Crypto.

## Steps

### 1. Select Strategy Configuration

Identify the configuration file to test:

```powershell
# Example: USDJPY Prototype
$config = "StrategyFactory/config/usdjpy_prototype.json"
```

### 2. Run Stress Test

```powershell
python StrategyFactory/run_stress_test.py --config StrategyFactory/config/usdjpy_prototype.json
```

### 3. Analyze Robustness

Review the summary table. A robust strategy should be profitable on **correlated pairs**:
- If it works on USDJPY, it should likely work on EURJPY or GBPJPY
- Cross-asset validation indicates genuine edge vs curve-fitting

## Robustness Criteria

| Test | Pass Criteria |
|------|---------------|
| Correlated Pairs | Profitable on 60%+ |
| Uncorrelated Pairs | Not significantly negative |
| Different Asset Classes | At least neutral |

## Test Universe

### Forex Majors
EURUSD, GBPUSD, USDJPY, AUDUSD, USDCAD, USDCHF, NZDUSD

### Yen Crosses
EURJPY, GBPJPY, AUDJPY, CADJPY, NZDJPY, CHFJPY

### Commodities
XAUUSD (Gold), XAGUSD (Silver), USOIL

### Crypto
BTCUSD, ETHUSD

## Output

- `StrategyFactory/reports/stress_test_[strategy]_[timestamp].json`
- Summary table with per-asset performance
