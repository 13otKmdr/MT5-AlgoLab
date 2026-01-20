# Multi-Currency Portfolio Strategy

**Standalone Trading System for 23 Forex Pairs**

## 🎯 Overview

This is a **production-ready**, **standalone** multi-currency portfolio executor that:
- Manages 23 forex pairs simultaneously
- Enforces 2% maximum risk per currency
- Dynamically loads optimized indicator combinations per pair
- Runs independently without any external dependencies on MT5-AlgoLab

## 📦 Package Structure

```
portfolio/
├── core/           # Core execution logic
├── bridge/         # MT5 connectivity
├── indicators/     # 42 custom indicators
├── risk/           # Currency exposure manager
├── strategies/     # Dynamic strategy loader
config/             # Portfolio configurations
output/             # Trade logs and results
logs/               # System logs
```

## 🚀 Quick Start

### 1. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 2. Configure MT5
Ensure MetaTrader5 is installed and running.

### 3. Run Portfolio
```powershell
# Paper Trading (Recommended First)
python -m portfolio.executor --config config/portfolio_config.json

# Live Trading (After Verification)
python -m portfolio.executor --config config/portfolio_config.json --live
```

## ⚙️ Configuration

Edit `config/portfolio_config.json` to:
- Adjust risk parameters
- Enable/disable specific pairs
- Modify indicator parameters

## 🔒 Risk Management

- **Currency Exposure**: Max 2% per currency across all trades
- **Position Sizing**: Dynamic based on ATR
- **Stop Loss**: ATR-based (1.5x default)

## 📊 Monitoring

Logs are written to:
- `logs/portfolio_executor.log` - Execution logs
- `output/` - Trade history and performance

## 🛠️ Deployment

For VPS deployment, see `README_DEPLOY.md`.

## 📝 License

Proprietary - AlgoLab Trading System

---

**Generated**: 2026-01-20T13:16:09.875964
**Source**: MT5-AlgoLab Discovery Engine
