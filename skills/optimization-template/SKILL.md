---
name: optimization-template
description: Template for creating new Optimization mission directives
---

# Optimization Template Skill

Use this template when creating new Optimization mission directives.

## Template Structure

```markdown
---
title: Directive: Optimize [Strategy Name]
description: [Brief description]
type: optimization-directive
---

# Directive: Optimize [Strategy Name]

## 1. Objective
Refine the raw discovery strategy to maximize stability and robustness. Avoid over-fitting.

## 2. Pre-flight Checklist
- [ ] Base strategy has positive expectancy in discovery
- [ ] Parameter ranges are logical (not infinite)
- [ ] OOS (Out of Sample) period is reserved (30% of data)

## 3. Configuration
**Script:** `execution/run_optimization.py`

| Parameter | Range | Step |
|-----------|-------|------|
| StopLoss | `[Min-Max]` | `[Step]` |
| TakeProfit | `[Min-Max]` | `[Step]` |
| Indicator Period | `[Min-Max]` | `[Step]` |

## 4. Robustness Criteria (The Gauntlet)
A strategy PASSES only if:
1. **OOS Profit** > 0
2. **Sharpe Difference** (In-Sample vs Out-Sample) < 20%
3. **Stability Score** > 0.7

## 5. Execution Steps
1. Run `execution/run_optimization.py --strategy [Path] --oos 0.3`
2. Run Walk-Forward Analysis (WFA)
3. Stress test with `execution/run_stress_test.py`

## 6. Decision Tree
- **IF** OOS fails (negative profit):
  - **THEN**: Discard strategy. Do not re-optimize (prevents curve fitting).
- **IF** Parameter sensitivity is high (spiky landscape):
  - **THEN**: Discard. Strategy is fragile.

## 7. Final Deliverable
- `output/strategies/[Symbol]_[StrategyID]_optimized.json`
```

## Key Principles

1. **OOS Testing**: Always reserve 30% of data for out-of-sample testing
2. **No Re-optimization**: If OOS fails, discard - don't keep tweaking
3. **Stability Score**: Measures how consistent returns are across periods
4. **Walk-Forward**: Tests adaptability to changing market conditions
