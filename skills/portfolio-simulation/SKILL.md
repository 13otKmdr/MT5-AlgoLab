---
name: portfolio-simulation
description: Simulate a portfolio of strategies across 28 pairs with currency exposure limits
---

# Portfolio Simulation Skill

Simulate trading the 28 Major Pairs simultaneously with currency exposure limits.

## Overview

Trade all 28 pairs derived from the 8 major currencies (USD, EUR, JPY, GBP, AUD, CAD, CHF, NZD), ensuring total risk exposure to any single currency never exceeds 2%.

## Pairs

### Majors (7)
EURUSD, GBPUSD, USDJPY, AUDUSD, USDCAD, USDCHF, NZDUSD

### Crosses (21)
EURGBP, EURJPY, EURAUD, EURCAD, EURCHF, EURNZD, GBPJPY, GBPAUD, GBPCAD, GBPCHF, GBPNZD, AUDJPY, AUDCAD, AUDCHF, AUDNZD, CADJPY, CADCHF, CHFJPY, NZDJPY, NZDCAD, NZDCHF

## Prerequisites

- Valid strategies for the 28 target pairs
- If missing, run `/run_discovery` for missing pairs first

## Steps

### 1. Configure Portfolio

Create/Edit `Analysis/portfolio_config.json`:
- List all 28 Symbols and their assigned strategy headers
- Set `MaxCurrencyRisk = 0.02` (2%)

### 2. Run Simulation

```bash
python Analysis/portfolio_simulator.py --config Analysis/portfolio_config.json
```

### 3. Analyze Report

Review `Analysis/reports/portfolio_report.csv`:
- Check for "Rejected Trades" due to Currency Risk limits
- Validate that `Max Drawdown` for the Portfolio is lower than individual strategy drawdowns (correlation benefit)

## Key Metrics

| Metric | Target |
|--------|--------|
| Max Currency Exposure | < 2% |
| Portfolio Drawdown | < Individual Drawdowns |
| Correlation Benefit | Positive (risk reduction) |
