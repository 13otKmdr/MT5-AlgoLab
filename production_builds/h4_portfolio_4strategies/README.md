# H4 Portfolio - 4 Validated Strategies

**Production Build Version:** 1.0.0  
**Created:** 2026-01-31  
**Timeframe:** H4 (4-Hour)  
**Total Strategies:** 4

---

## Portfolio Overview

This production build contains 4 strategies that passed comprehensive backtest validation on the H4 timeframe, including Monte Carlo stress testing and In-Sample/Out-of-Sample validation.

### Performance Summary

| Metric | Value |
|--------|-------|
| **Average Sharpe Ratio** | 4.68 |
| **Average Win Rate** | 63.3% |
| **Average Profit Factor** | 2.24 |
| **Total Backtest Trades** | 115 |
| **Monte Carlo Risk of Ruin** | 0% (all strategies) |

### Individual Strategies

| Symbol | Sharpe | Win Rate | Profit Factor | Trades | Status |
|--------|--------|----------|---------------|--------|--------|
| **EURCAD** | 10.50 ⭐ | 77.8% | 4.35 | 27 | Best Performer |
| **USDMXN** | 4.56 | 66.7% | 1.93 | 24 | High Performance |
| **NZDUSD** | 2.89 | 57.9% | 1.56 | 19 | Solid |
| **NZDJPY** | 0.76 | 51.1% | 1.13 | 45 | Conservative |

---

## Strategy Details

### 1. EURCAD-H4 (Best Performer)
- **Indicators:** Aroon → DMI → HullMA → WAE → CCI Exit
- **Max Drawdown:** 4.03%
- **Total Return:** 49.64% (backtest period)
- **Config:** `strategies/eurcad_h4.json`

### 2. USDMXN-H4 (High Sharpe)
- **Indicators:** TRIX → DMI → HullMA → WAE → CCI Exit
- **Max Drawdown:** 2.39%
- **Total Return:** 3.68% (backtest period)
- **Config:** `strategies/usdmxn_h4.json`

### 3. NZDUSD-H4 (Solid Performer)
- **Indicators:** Aroon → AwesomeOscillator → SMA → WAE → ROC Exit
- **Max Drawdown:** 7.53%
- **Total Return:** 5.86% (backtest period)
- **Config:** `strategies/nzdusd_h4.json`

### 4. NZDJPY-H4 (Conservative)
- **Indicators:** Aroon → Momentum → SMA → ADX → ROC Exit
- **Max Drawdown:** 17.78%
- **Total Return:** 4.72% (backtest period)
- **Config:** `strategies/nzdjpy_h4.json`

---

## Risk Management

### Currency Exposure

⚠️ **WARNING:** USD exposure is high (3 of 4 strategies involve USD)

| Currency | Strategies | Max Exposure |
|----------|------------|--------------|
| USD | 3 | 6.0% |
| NZD | 2 | 6.0% |
| EUR | 1 | 2.0% |
| CAD | 1 | 2.0% |
| JPY | 1 | 2.0% |
| MXN | 1 | 2.0% |

### Position Sizing
- **Risk Per Trade:** 2%
- **Max Portfolio Risk:** 6%
- **Max Currency Exposure:** 6%
- **Emergency Stop:** 5% daily loss limit

See `risk_limits.json` for full risk management rules.

---

## Quick Start

### Prerequisites
- MT5 Terminal installed and running
- Python 3.9+ with dependencies installed
- Minimum account balance: $25,000 (recommended: $50,000)
- All 4 symbols available in your broker

### Installation
1. Verify MT5 symbols are available:
   ```bash
   python execution/list_symbols.py | grep -E "EURCAD|NZDUSD|NZDJPY|USDMXN"
   ```

2. Review and update symbol mappings if needed:
   - See `deployment/mt5_symbols.txt`
   - Update `broker_symbols` in each strategy JSON if necessary

3. Configure portfolio settings:
   - Review `portfolio_config.json`
   - Review `risk_limits.json`
   - Adjust risk parameters for your account size

4. Deploy strategies (see `deployment/install_guide.md` for detailed steps)

---

## Files Structure

```
h4_portfolio_4strategies/
├── README.md                    # This file
├── portfolio_config.json        # Portfolio-level settings
├── risk_limits.json            # Risk management rules
├── strategies/
│   ├── eurcad_h4.json          # EURCAD strategy config
│   ├── nzdusd_h4.json          # NZDUSD strategy config
│   ├── nzdjpy_h4.json          # NZDJPY strategy config
│   └── usdmxn_h4.json          # USDMXN strategy config
└── deployment/
    ├── mt5_symbols.txt         # Broker symbol mappings
    └── install_guide.md        # Installation instructions
```

---

## Important Notes

1. **H4 Timeframe:** All strategies run on 4-hour candles. Check for signals every 4 hours.

2. **News Filter:** All strategies have news filter enabled. Ensure your MT5 has a news feed configured.

3. **Currency Exposure:** Monitor USD exposure carefully - 3 strategies use USD. Use `risk_limits.json` to enforce exposure limits.

4. **Correlation Risk:** NZDUSD and NZDJPY are correlated (both use NZD). Limit to max 2 concurrent positions.

5. **Account Size:** Minimum $25,000 recommended to handle drawdowns and maintain proper position sizing across 4 strategies.

---

## Support & Documentation

- **Installation Guide:** `deployment/install_guide.md`
- **Symbol Mappings:** `deployment/mt5_symbols.txt`
- **Discovery Results:** See original backtest reports in `StrategyFactory/reports/`
- **System Documentation:** See main repository `GEMINI.md`

---

## Version History

**v1.0.0** (2026-01-31)
- Initial production build
- 4 validated H4 strategies
- Comprehensive risk management
- Full backtest validation with Monte Carlo testing

**Discovery Sources:**
- FX Tier 1 H4: EURCAD, NZDUSD
- FX Tier 2 H4: NZDJPY
- FX Tier 4 H4: USDMXN
