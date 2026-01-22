---
title: Directive Template: Discovery Mission
description: Template for new Discovery missions.
type: template
mission_type: Discovery
---

# Directive: [Mission Name]

## 1. Objective
[Brief one-sentence description of the discovery goal. e.g., "Find a mean-reversion strategy for EURUSD H1 with Sharpe > 1.5"]

## 2. Pre-flight Checklist (Quality Gates)
Before running discovery, verify:
- [ ] Data quality is > 99% for target timeframe
- [ ] No major news events in the simulation window (or aware of impact)
- [ ] Spread settings match current liquidity conditions

## 3. Configuration
**Script:** `execution/run_discovery.py`

| Parameter | Value |
|-----------|-------|
| Symbol | `[Symbol]` |
| Timeframe | `[Timeframe]` |
| Indicators | `[List or 'ALL']` |
| Risk % | `[Start Risk]` |
| OptimizationMetric | `[e.g., Sharpe, ProfitFactor]` |

## 4. Execution Steps
1. Run `execution/run_discovery.py --symbol [Symbol] --timeframe [Timeframe]`
2. Analyze output in `output/discovery/[Symbol]/report.md`
3. Verify top 3 candidates manually

## 5. Decision Tree / Edge Cases

- **IF** Zero strategies found:
  - **THEN**: loosen criteria (e.g., lower min trades) OR add more indicators.
- **IF** Sharpe < 1.0 on all results:
  - **THEN**: Abort. This pair/timeframe may be inefficient.
- **IF** Execution time > 4 hours:
  - **THEN**: Reduce indicator set or optimize date range.

## 6. Output Artifacts
- `output/discovery/[Symbol]/candidates.json`
- `output/discovery/[Symbol]/performance_matrix.csv`
