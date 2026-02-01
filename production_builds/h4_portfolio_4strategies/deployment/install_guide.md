# Installation Guide - H4 Portfolio (4 Strategies)

This guide walks you through deploying the 4-strategy H4 portfolio to your MT5 terminal.

---

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Pre-Deployment Checklist](#pre-deployment-checklist)
3. [Installation Steps](#installation-steps)
4. [Verification](#verification)
5. [Going Live](#going-live)
6. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required
- ✅ MT5 Terminal installed and logged in
- ✅ Python 3.9+ with MT5-AlgoLab dependencies
- ✅ MT5 terminal running (required for strategy operations)
- ✅ News feed configured in MT5 (for news filter)
- ✅ Minimum account balance: $25,000 (recommended: $50,000)

### Symbols Required
Your broker must offer all 4 symbols:
- EURCAD
- NZDUSD  
- NZDJPY
- USDMXN

---

## Pre-Deployment Checklist

### 1. Verify MT5 Connection
```bash
cd C:\Users\Administrator\Documents\MT5-AlgoLab
python DiscoveryEngine/health_check.py
```

**Expected output:**
```
MT5 TERMINAL: CONNECTED
CONNECT TIME: <X>ms
HEARTBEAT: OK
DATA FLOW: OK
```

### 2. Verify Symbol Availability
```bash
python execution/list_symbols.py | findstr /C:"EURCAD" /C:"NZDUSD" /C:"NZDJPY" /C:"USDMXN"
```

**Expected:** All 4 symbols should appear in the output.

**If symbols have suffixes** (e.g., `EURCAD.sim` for FTMO VPS):
1. Note the suffix pattern
2. Update each strategy JSON file's `broker_symbols` section
3. Or use the environment switcher: `python execution/switch_environment.py`

### 3. Check Historical Data
Verify each symbol has sufficient historical data for backtesting:

```bash
python -c "import MetaTrader5 as mt5; mt5.initialize(); print('EURCAD bars:', len(mt5.copy_rates_from_pos('EURCAD', mt5.TIMEFRAME_H4, 0, 1000))); mt5.shutdown()"
```

Repeat for NZDUSD, NZDJPY, USDMXN. Each should return 1000+ bars.

---

## Installation Steps

### Step 1: Review Portfolio Configuration

Open and review: `production_builds/h4_portfolio_4strategies/portfolio_config.json`

**Key settings to verify:**
```json
{
  "global_settings": {
    "max_concurrent_positions": 4,     // Max 4 strategies running simultaneously
    "max_daily_trades": 8              // Safety limit
  },
  "risk_management": {
    "risk_per_trade_pct": 2.0,         // 2% risk per trade
    "max_portfolio_risk_pct": 6.0,     // Max 6% total risk (3 concurrent at 2% each)
    "max_exposure_per_currency_pct": 6.0  // Currency exposure limit
  }
}
```

**Adjust if needed** based on your account size and risk tolerance.

### Step 2: Review Risk Limits

Open and review: `production_builds/h4_portfolio_4strategies/risk_limits.json`

**Pay special attention to:**
- **USD exposure:** 3 strategies use USD (max 6% exposure)
- **NZD correlation:** NZDUSD and NZDJPY both use NZD (max 2 concurrent)
- **Drawdown limits:** Portfolio-wide max 15% drawdown

### Step 3: Update Symbol Mappings (if needed)

If your broker uses symbol suffixes (e.g., `.sim`, `.raw`):

1. Open `deployment/mt5_symbols.txt` and note the pattern
2. Update each strategy JSON file in `strategies/` folder:

```json
"deployment": {
  "broker_symbols": {
    "ftmo": "EURCAD.sim",
    "local": "EURCAD",
    "your_broker": "EURCAD.your_suffix"  // ← Add your broker here
  }
}
```

**Or use the automated switcher:**
```bash
python execution/switch_environment.py --target ftmo  # For FTMO VPS (.sim suffix)
python execution/switch_environment.py --target local # For local (no suffix)
```

### Step 4: Validate Strategy Configurations

Test that all strategy JSON files are valid:

```bash
cd production_builds/h4_portfolio_4strategies

# Validate JSON syntax
python -m json.tool strategies/eurcad_h4.json > nul
python -m json.tool strategies/nzdusd_h4.json > nul
python -m json.tool strategies/nzdjpy_h4.json > nul
python -m json.tool strategies/usdmxn_h4.json > nul

echo "All JSON files are valid!"
```

---

## Verification

### Test 1: Dry-Run Backtest (Recommended)

Before going live, run a quick backtest to verify the strategy works:

```bash
cd C:\Users\Administrator\Documents\MT5-AlgoLab

# Test EURCAD strategy (best performer)
python StrategyFactory/backtesting/engine.py \
  --symbol EURCAD.sim \
  --timeframe H4 \
  --strategy production_builds/h4_portfolio_4strategies/strategies/eurcad_h4.json
```

**Expected:** Backtest should complete without errors and show positive results.

Repeat for other strategies if desired.

### Test 2: Symbol Data Retrieval

Verify the system can retrieve indicator data for each symbol:

```bash
# Test EURCAD with HullMA (its baseline indicator)
python -c "
from DiscoveryEngine.bridge.mt5_client import MT5Client
client = MT5Client()
client.connect()
data = client.get_price_data('EURCAD.sim', 'H4', 100)
print(f'Retrieved {len(data)} bars for EURCAD')
client.disconnect()
"
```

### Test 3: Portfolio Risk Calculator

Verify currency exposure tracking works:

```python
# Run this in Python interactive shell
import json

with open('production_builds/h4_portfolio_4strategies/risk_limits.json') as f:
    limits = json.load(f)

# Check USD exposure (3 strategies)
usd_strategies = limits['currency_exposure_limits']['USD']['strategies_using']
print(f"USD strategies: {usd_strategies}")
print(f"Max USD exposure: {limits['currency_exposure_limits']['USD']['max_exposure_pct']}%")
```

---

## Going Live

### Option A: Manual Deployment (Recommended for First Time)

1. **Start with 1 strategy** (recommend EURCAD - best performer)
2. **Load strategy** into your trading system
3. **Monitor for 1 week** on H4 timeframe
4. **Add strategy 2** (USDMXN) if first performs well
5. **Gradually add** remaining strategies (NZDUSD, NZDJPY)

### Option B: Full Portfolio Deployment

If you're confident after backtesting:

1. Load all 4 strategy configurations
2. Enable portfolio-wide risk management
3. Set up monitoring/alerts for:
   - Currency exposure (especially USD)
   - Daily drawdown
   - Correlation between NZDUSD and NZDJPY

### Monitoring Checklist

**Daily:**
- [ ] Check open positions and current exposure
- [ ] Verify no single currency exceeds 6% exposure
- [ ] Monitor daily P&L vs limits (5% daily stop)

**Weekly:**
- [ ] Review win rates vs backtest expectations
- [ ] Check Sharpe ratio vs backtest
- [ ] Verify news filter is working (no trades during major news)

**Monthly:**
- [ ] Review all 4 strategies performance
- [ ] Disable underperforming strategies (Sharpe < 0.5 for 30 days)
- [ ] Check currency correlation shifts

---

## Troubleshooting

### Issue: "Symbol not found"

**Solution 1:** Update symbol names in strategy JSON files to match your broker.

**Solution 2:** Use environment switcher:
```bash
python execution/switch_environment.py --target ftmo  # or local
```

### Issue: "Insufficient historical data"

**Solution:** Download more history from MT5:
1. Open MT5 terminal
2. Open chart for symbol (e.g., EURCAD)
3. Set timeframe to H4
4. Press `Home` key to load maximum history
5. Wait for bars to load
6. Repeat for all 4 symbols

### Issue: "News filter not working"

**Solution:** Enable news feed in MT5:
1. Tools → Options → News
2. Enable news feed
3. Verify news items appear in MT5 news tab

### Issue: "Strategies not taking trades"

**Checklist:**
- [ ] MT5 terminal is running
- [ ] AutoTrading is enabled in MT5
- [ ] All 4 symbols are in Market Watch
- [ ] H4 timeframe data is up to date
- [ ] News filter is not blocking trades
- [ ] Currency exposure limits not exceeded

### Issue: "High USD exposure warning"

**This is expected** - 3 of 4 strategies use USD.

**Solutions:**
1. Monitor USD exposure carefully (max 6%)
2. Consider disabling one USD strategy if exposure is consistently maxed
3. Prioritize EURCAD and USDMXN (higher Sharpe ratios) over NZDUSD/NZDJPY if reducing exposure

---

## Support

For issues not covered in this guide:

1. Check main system documentation: `GEMINI.md`
2. Run health check: `python DiscoveryEngine/health_check.py`
3. Review strategy backtest reports in `StrategyFactory/reports/`

---

## Safety Reminders

- ⚠️ Start small - test with 1 strategy first
- ⚠️ Never exceed risk limits in `risk_limits.json`
- ⚠️ Monitor USD exposure (3 strategies)
- ⚠️ Enable emergency stop (5% daily loss limit)
- ⚠️ Backtest on demo account before live deployment
- ⚠️ Keep MT5 terminal running at all times when trading

---

**Good luck with your H4 portfolio!**

Last updated: 2026-01-31
