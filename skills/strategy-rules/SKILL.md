---
name: strategy-rules
description: NNFX strategy rules reference for FTMO challenge (Swing)
---

# Strategy Rules Skill

Reference for the systematic, rule-based NNFX strategy for FTMO challenge (Swing).

## Strategy Components

### Indicators

| Component | Role |
|-----------|------|
| **Baseline** | Trend filter and entry anchor |
| **Confirmation 1** | Primary entry signal |
| **Confirmation 2** | Secondary confirmation |
| **Volume** | Volume/Volatility confirmation |
| **Exit** | Dedicated exit signal |

## Entry Rules

### Standard Entry Conditions
All must be true simultaneously:
- Baseline Direction agrees with trade (price above/below baseline)
- C1 (Trigger) Signal agrees with trade direction
- C2 (Confirmation) Signal agrees with trade direction
- Volume Indicator confirms (active market conditions)

Entry is valid when all indicators are **currently aligned** - no requirement for the trigger to have "just flipped".

### Bridge Too Far
Applies to Baseline Entry setups ONLY.

If C1 gave a signal **7 or more candles BEFORE** the baseline cross, AND C1 held that signal continuously until the baseline crossed, you do NOT take the trade. The signal is stale.

- **Threshold**: 7 candles
- **Check**: C1 signal age at baseline cross

## Trade Management

### Risk
- Type: ATR-based
- Risk per trade: Variable (based on SL distance)
- Leverage cap: 33

### Position Structure (Split Position)

| Part | Action | Trigger |
|------|--------|---------|
| **Part 1** | Close at Profit Target | 1.0 x ATR |
| **Part 2** | Run until Exit Signal | Exit Indicator triggers |

When Part 1 closes, move Part 2 stop loss to Break Even.

## FTMO Guidelines

| Parameter | Challenge | Verification |
|-----------|-----------|--------------|
| **Profit Target** | 10% | 5% |
| **Max Daily Loss** | 5% (equity) | 5% (equity) |
| **Max Total Loss** | 10% (balance) | 10% (balance) |

### Swing Account Allowances
- News trading: Allowed
- Weekend holding: Allowed
- Hedging: Allowed

## Quick Reference

```
Entry = Baseline + C1 + C2 + Volume (all aligned)
Exit = Exit Indicator Signal OR BE Stop Hit
Risk = ATR-based position sizing
```
