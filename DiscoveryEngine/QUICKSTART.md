# Discovery Engine - Quick Start Guide

Get up and running with the Discovery Engine in 5 minutes.

## Prerequisites

- Python 3.9+ installed
- MetaTrader 5 installed and running
- Administrative privileges (for DLL imports in MT5)

## Step 1: Install Python Dependencies

```bash
cd DiscoveryEngine
pip install -r requirements.txt
```

This installs:
- `pyzmq` - ZeroMQ Python bindings
- `numpy` - Numerical computing
- `pandas` - Data manipulation

## Step 2: Install MQL5 ZeroMQ Library

1. Download `mql-zmq` from: https://github.com/dingmaotu/mql-zmq
2. Extract and copy:
   - `Include/Zmq/*` ’ `MT5_DATA_FOLDER/MQL5/Include/Zmq/`
   - `Libraries/*.dll` ’ `MT5_DATA_FOLDER/MQL5/Libraries/`

**Find your MT5 Data Folder**: In MT5, go to `File ’ Open Data Folder`

## Step 3: Compile and Run MT5 Server

1. Open MetaTrader 5
2. Open MetaEditor (F4)
3. Open `MT5/Experts/ZeroMQ_Server.mq5`
4. Click "Compile" (F7)
5. Attach the EA to any chart:
   - Drag `ZeroMQ_Server` from Navigator ’ Expert Advisors onto a chart
   - Click "Yes" to enable DLL imports
   - Click "Yes" to enable AutoTrading
6. Verify in the "Experts" tab:
   ```
   ZeroMQ Discovery Server Starting
   ZeroMQ Server bound to tcp://*:5555
   Server ready to receive commands
   ```

## Step 4: Configure Your Strategy Tests

Edit [config/strategies.json](config/strategies.json):

```json
{
  "testing_parameters": {
    "lookback_bars": 1000,
    "forward_test_candles": 10,
    "minimum_win_rate": 0.50,
    "minimum_edge_score": 1.0
  }
}
```

**Key Parameters:**
- `lookback_bars`: How much historical data to fetch
- `forward_test_candles`: How many bars forward to test each entry
- `minimum_win_rate`: Filter (0.50 = 50%)
- `minimum_edge_score`: Filter (1.0 = good edge)

## Step 5: Run Discovery!

### Quick Test (10 strategies)
```bash
python run.py --max-tests 10
```

### Full Run
```bash
python run.py
```

### Custom Run
```bash
python run.py --symbol GBPUSD --timeframe H4 --name "GBP H4 Test"
```

### View Previous Results
```bash
python run.py --list-only --top 10
```

## Expected Output

```
======================================================================
             Discovery Engine - Python + ZeroMQ + MT5
======================================================================

Configuration: config/strategies.json
Database: database/results.sqlite
Symbol: EURUSD
Timeframe: H1

Starting Discovery Engine: Discovery Run
Connected to MT5 at tcp://localhost:5555
Generated 108 strategy combinations

[1/108] Testing: SuperTrend_10_3.0_x_Stochastic_5_3_3
 Strategy PASSED - Win Rate: 54.2%, Edge Score: 1.23

[2/108] Testing: SuperTrend_10_3.0_x_ADX_14
 Strategy FAILED

...

Discovery complete: 42 passed, 66 failed
Results exported to candidates_Discovery_Run.json

======================================================================
Top 5 Strategies:
======================================================================

1. SuperTrend_14_2.0_x_CCI_20
   Win Rate: 58.3%
   Edge Score: 1.89
   Profit Factor: 2.1
   Total Trades: 45

2. RSI_21_x_Stochastic_14_3_3
   Win Rate: 55.7%
   Edge Score: 1.54
   Profit Factor: 1.8
   Total Trades: 38

...
```

## Output Files

After running, you'll have:

1. **Database**: `database/results.sqlite`
   - All tested strategies
   - Performance metrics
   - Individual trades

2. **JSON Export**: `candidates_[RUN_NAME].json`
   - Passing strategies only
   - Ready for Strategy Factory

3. **Log File**: `discovery_engine.log`
   - Detailed execution log

## Troubleshooting

### "Failed to connect to MT5"
**Solution**:
- Check MT5 is running
- Verify ZeroMQ_Server EA is attached and running
- Look for green "AutoTrading" button in MT5

### "Failed to load indicator"
**Solution**:
- Check indicator path in `strategies.json`
- Verify indicator exists: `MT5_DATA_FOLDER/MQL5/Indicators/[PATH]`
- Try compiling the indicator in MetaEditor

### "Insufficient data"
**Solution**:
- Download more historical data in MT5
- Reduce `lookback_bars` in config
- Choose a more liquid symbol/timeframe

### Permission Errors (Windows)
**Solution**:
- Run command prompt as Administrator
- Ensure DLL imports are enabled in MT5:
  - Tools ’ Options ’ Expert Advisors
  - Check "Allow DLL imports"

## Next Steps

1. **Analyze Results**: Review `candidates_*.json` for passing strategies
2. **Refine Filters**: Adjust `minimum_win_rate` and `minimum_edge_score`
3. **Add Indicators**: Expand `strategies.json` with more indicators
4. **Multi-Symbol**: Run discovery on different symbols
5. **Strategy Factory**: Import candidates for deep backtesting

## Command-Line Options

```bash
python run.py --help

Options:
  --config PATH       Config file (default: config/strategies.json)
  --db PATH           Database file (default: database/results.sqlite)
  --name NAME         Run name (default: Discovery Run)
  --symbol SYMBOL     Trading symbol (default: EURUSD)
  --timeframe TF      Timeframe (default: H1)
  --max-tests N       Limit test count (default: all)
  --top N             Show top N strategies (default: 5)
  --list-only         Only list results, don't run tests
```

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
A: No. The MT5 server handles one connection at a time. Run sequentially or use multiple MT5 instances on different ports.

**Q: Can I stop and resume?**
A: No resume yet. Use `--max-tests` to run in batches. Results are saved after each test.

**Q: What if MT5 crashes?**
A: Restart MT5, reattach the EA, and re-run. The database saves progress.

## Support

See [README.md](README.md) for full documentation.

For issues, check `discovery_engine.log` first.
