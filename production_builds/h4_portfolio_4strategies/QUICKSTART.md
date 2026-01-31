# Quick Start: Live Trading

## One-Click Launch

Simply **double-click** `run_live.bat` in the MT5-AlgoLab directory to start live trading.

```
C:\Users\Administrator\Documents\MT5-AlgoLab\run_live.bat
```

## What It Does

The launcher will:
1. ✅ Check if MT5 Terminal is running
2. ✅ Verify Python environment
3. ✅ Verify portfolio configuration exists
4. ✅ Start the live trading system
5. ✅ Monitor all4 strategies (EURCAD, USDMXN, NZDUSD, NZDJPY)

## Before You Start

### Prerequisites
- [ ] MT5 Terminal is running and logged in
- [ ] All 4 symbols are in Market Watch
- [ ] AutoTrading is enabled in MT5
- [ ] You have reviewed `risk_limits.json`
- [ ] You understand the 2% risk per trade

### Test First (Recommended)
Run on **demo account** for at least 1 week before going live!

## What You'll See

When running, the console will show:
```
[Cycle 1] 2026-01-31 06:00:00
  Open positions: 0
  Balance: $50000.00 | Equity: $50000.00
  [EURCAD.sim] No position - waiting for signal
  [USDMXN.sim] No position - waiting for signal
  [NZDUSD.sim] No position - waiting for signal
  [NZDJPY.sim] No position - waiting for signal
```

### When a Trade Opens
```
[EURCAD.sim] Position active - monitoring
```

## Monitoring

### Check Every Day
- Review open positions in MT5
- Check `live/h4_portfolio_trading.log` for detailed logs
- Verify currency exposure limits not exceeded

### Emergency Stop
The system has built-in emergency stops:
- **5% daily loss:** Trading halts automatically
- **10% weekly loss:** Review and adjust
- **Press Ctrl+C:** Stop trading manually

## Stopping the System

Press **Ctrl+C** in the console window to stop gracefully.

The system will:
1. Stop monitoring for new signals
2. Leave existing positions open
3. Disconnect from MT5

> **Note:** Stopping the system does NOT close your open positions. You must close them manually in MT5 if desired.

## Log Files

- **Live trading log:** `live/h4_portfolio_trading.log`
- **Error debugging:** Check this log if issues occur

## Troubleshooting

### "MT5 Terminal not detected"
**Solution:** Start MT5 Terminal first, then run `run_live.bat`

### "Python not found"
**Solution:** Activate your Python environment before running, or install Python 3.9+

### "Portfolio config not found"
**Solution:** Ensure you're running from the MT5-AlgoLab directory

### No trades happening
**Checklist:**
- [ ] MT5 AutoTrading enabled (green button)
- [ ] All 4 symbols in Market Watch
- [ ] H4 timeframe (trades only happen on 4-hour bar close)
- [ ] News filter not blocking (check MT5 news)
- [ ] Currency exposure limits not maxed out

## Portfolio Settings

**Configured in:** `production_builds/h4_portfolio_4strategies/portfolio_config.json`

**Key settings:**
- Risk per trade: 2%
- Max concurrent positions: 4
- Max daily trades: 8
- Currency exposure limit: 6%

**To adjust:** Edit the JSON file before starting.

## Safety Reminders

⚠️ **START WITH DEMO ACCOUNT**  
⚠️ **Monitor daily** for first 2 weeks  
⚠️ **Never risk more than 2% per trade**  
⚠️ **Keep MT5 running** when system is active  
⚠️ **Check logs daily**  

---

For full documentation, see:
- `production_builds/h4_portfolio_4strategies/README.md`
- `production_builds/h4_portfolio_4strategies/deployment/install_guide.md`
