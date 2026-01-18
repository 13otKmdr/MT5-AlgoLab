# Discovery Engine - Quick Start Guide

## 1. Setup

### Prerequisites
- Windows OS (required for MetaTrader 5)
- Python 3.8+
- MetaTrader 5 Terminal installed

### Installation

1. **Install Python Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Strategies**:
   - Copy `config/strategies.example.json` to `config/strategies.json` (if needed) or edit existing.

## 2. Running Discovery

1. **Start MT5 Terminal**
2. **Run Discovery Engine**:
   ```bash
   python DiscoveryEngine/run.py --symbol EURUSD --timeframe H1
   ```

## 3. Viewing Results

The engine outputs:
1. **Console**: Top strategies found live
2. **Database**: `database/results.sqlite` (All tests)
3. **JSON**: `database/candidates.json` (Passing strategies)

## Performance Tips

1. **Start Small**: Use `--max-tests 10` to validate setup
2. **Limit Parameters**: Fewer parameter combinations = faster tests
3. **Use Faster Timeframes**: M15/H1 for quick iterations, H4/D1 for final tests
4. **Batch Processing**: Run overnight for full discovery
5. **Database Cleanup**: Delete `results.sqlite` to start fresh

## FAQ

**Q: How long does a full discovery take?**
A: Depends on combinations. ~100 strategies = 5-10 minutes. ~1000 strategies = 1-2 hours.

**Q: Can I run multiple discoveries in parallel?**
A: No. The MT5 client handles one connection. Run sequentially or use multiple MT5 instances on different ports.

**Q: Can I stop and resume?**
A: No resume yet. Use `--max-tests` to run in batches. Results are saved after each test.
