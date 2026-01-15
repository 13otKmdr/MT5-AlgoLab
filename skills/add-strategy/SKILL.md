---
name: add-strategy
description: Guide for adding new NNFX strategies to the Discovery Engine configuration
---

# Add Strategy Skill

This skill guides you through modifying the `DiscoveryEngine/config/strategies.json` file to test new indicators or parameter sets.

## Configuration Structure

The configuration is a JSON file with two main lists: `triggers` and `confirmations`. The engine tests the Cartesian product (All Triggers x All Confirmations).

### Adding a Trigger
Add an object to the `triggers` list:
```json
{
  "name": "NNFX-Strategy\\Triggers\\MACD",  // Path related to MQL5/Indicators
  "parameters": [12, 26, 9],              // Indicator inputs in order
  "buffer_index": 0,                      // Which buffer holds the signal line?
  "config": {
    "signal_type": "cross_zero",          // "cross_zero", "cross_threshold", "direction"
    "threshold": 0.0                      // Threshold value (e.g. 50 for RSI)
  }
}
```

### Adding a Confirmation
Add an object to the `confirmations` list:
```json
{
  "name": "NNFX-Strategy\\Confirmations\\Stochastic",
  "parameters": [5, 3, 3],
  "buffer_index": 0,
  "config": {
    "confirmation_type": "same_direction", // "same_direction", "threshold"
    "threshold": 0.0
  }
}
```

## Validation
After modifying the file, run the **Logic Verification** workflow to ensure the JSON is valid and the strategy logic handles the new parameters correctly.

```bash
python DiscoveryEngine/health_check.py --mode connectivity
```
