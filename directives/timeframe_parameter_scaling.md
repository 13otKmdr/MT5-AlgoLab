# Automatic Timeframe Parameter Scaling

**Purpose:** The discovery engine now automatically scales parameters based on timeframe. You only need to maintain H1-optimized configs - the system handles H4, D1, and other timeframes automatically.

## How It Works

1. **Config files use H1 base parameters** - All configs (even H4/D1) store H1-optimized values
2. **Timeframe field triggers scaling** - The `symbol_settings.timeframe` value determines what scaling to apply
3. **Scaling happens at runtime** - When an analyzer loads a config, `apply_timeframe_scaling()` adjusts parameters automatically

### Implementation

The scaling is implemented in `DiscoveryEngine/utils/timeframe_scaling.py` and integrated into all main analyzers:
- `main_trigger_analyzer.py`
- `main_confirmation_analyzer.py`
- `main_baseline_analyzer.py`
- `main_volume_analyzer.py`
- `main_exit_analyzer.py`

## Scaling Rules

### forward_bars (auto-adjusted)

| Timeframe | forward_bars | Real Duration |
|-----------|--------------|---------------|
| M1 | 60 | 1 hour |
| M5 | 48 | 4 hours |
| M15 | 32 | 8 hours |
| M30 | 16 | 8 hours |
| H1 | 14 | 14 hours (base) |
| H4 | 5 | 20 hours |
| D1 | 5 | 5 trading days |
| W1 | 3 | 3 weeks |

### data_count (auto-adjusted)

| Timeframe | data_count | Approx Duration |
|-----------|------------|-----------------|
| M1 | 10,000 | ~7 days |
| M5 | 10,000 | ~35 days |
| M15 | 8,000 | ~80 days |
| M30 | 6,000 | ~125 days |
| H1 | 5,000 | ~208 days |
| H4 | 3,000 | ~500 days |
| D1 | 2,500 | ~7 years |
| W1 | 500 | ~10 years |

### Indicator Periods (auto-scaled using sqrt)

The scaling factor is `sqrt(target_minutes / H1_minutes)`:
- H4: `sqrt(4)` ≈ **2.0x** H1 values
- D1: `sqrt(24)` ≈ **4.9x** H1 values

Example for CCI with H1 range `[14, 28, 2]`:
- H4: `[28, 56, 4]` (2x)
- D1: `[69, 137, 10]` (~5x)

### top_n_per_symbol (auto-disabled for longer TFs)

For H4, D1, W1, MN1: `top_n_per_symbol` is automatically set to 0 to prevent cascade filtering failures.

## Config File Guidelines

### DO: Use H1 base parameters everywhere

```json
{
    "symbol_settings": {
        "timeframe": "D1",        // <-- This triggers D1 scaling
        "data_count": 5000,       // <-- H1 base value (will be scaled to 2500)
        "forward_bars": 14        // <-- H1 base value (will be scaled to 5)
    },
    "indicators": [
        {
            "name": "CCI",
            "param_ranges": {
                "period": [14, 28, 2]  // <-- H1 base values (auto-scaled)
            }
        }
    ]
}
```

### DON'T: Pre-scale parameters manually

The config above will be auto-scaled to:
- `data_count`: 2500
- `forward_bars`: 5
- CCI period: `[69, 137, 10]`

If you manually pre-scale AND the system also scales, you'll get double-scaling.

## Creating New Configs

To create a new timeframe config:

1. **Copy the H1 config** as your template
2. **Change only these fields:**
   - `timeframe`: Set to target (H4, D1, etc.)
   - `output_file`: Update filename suffix
   - Input file references (e.g., `trigger_results_file`)
3. **Keep all param_ranges as H1 values** - they scale automatically

## Testing the Scaling

To verify scaling is working, add logging:

```python
from DiscoveryEngine.utils.timeframe_scaling import get_scaling_factor

scale = get_scaling_factor('D1')  # Returns ~4.9
print(f"D1 scaling factor: {scale}")
```

## Supported Timeframes

The system supports all MT5 timeframes:
- M1, M5, M15, M30
- H1 (base reference)
- H4
- D1
- W1
- MN1

---

*Updated: 2026-01-25*
*Automatic scaling replaces manual config maintenance*
