---
name: deep-discovery
description: Run deep brute-force discovery scan using all available indicators
---

# Deep Discovery Skill

Run the Discovery Engine in "Comprehensive Mode" to test all available indicators on a SINGLE user-defined pair.

## Steps

### 1. Define Target Symbol

Decide on the asset class:
- **Forex**: e.g., EURUSD
- **Crypto**: e.g., BTCUSD
- **Stock**: e.g., AAPL

Update `DiscoveryEngine/config/nnfx_strategies.json`:
```json
{
    "symbols": ["YOUR_CHOSEN_SYMBOL"]
}
```

### 2. Update Configuration

Edit `DiscoveryEngine/config/nnfx_strategies.json`:
- Set `timeframe` to a list: `["M5", "M15", "H1", "H4", "D1"]` or single string
- Ensure `indicators` list includes **ALL** available types (Volume, Trend, Momentum)

> **Tip**: The engine will iterate through ALL defined timeframes for the chosen symbol.

### 3. Run Discovery Engine

```bash
python DiscoveryEngine/main_nnfx.py --deep-scan
```

### 4. Review Results

Check `Validation Report` for top performers:
- Look for `Win Rate > 60%`
- Look for `Sharpe > 0.2`

### 5. Save Candidates

Copy promising configs to `StrategyFactory/candidates/` for optimization.

## Output

- `DiscoveryEngine/database/candidates.json`
- `DiscoveryEngine/reports/deep_discovery_[symbol].md`
