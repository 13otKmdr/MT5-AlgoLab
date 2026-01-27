# Historical Data Setup

This folder stores external historical data to extend MT5's limited broker history.

## Directory Structure

```
data/
├── raw/                    # Original M1 downloads (before resampling)
│   └── EURUSD_M1.csv
├── historical/             # Processed data (ready for backtesting)
│   ├── EURUSD_H1.csv
│   ├── EURUSD_H4.csv
│   └── EURUSD_D1.csv
└── README.md
```

## Data Sources

### Option 1: Dukascopy (Recommended)
- **URL:** https://www.dukascopy.com/swiss/english/marketwatch/historical/
- **Coverage:** 2003 to present for major pairs
- **Formats:** Tick, M1, H1, D1
- **How to use:**
  1. Select instrument and timeframe
  2. Download CSV
  3. Save as `data/historical/EURUSD_H1.csv`

### Option 2: HistData.com
- **URL:** https://www.histdata.com/download-free-forex-data/
- **Coverage:** 2000 to present
- **Format:** M1 only (needs resampling)
- **How to use:**
  1. Download M1 data (yearly files)
  2. Merge into single file: `data/raw/EURUSD_M1.csv`
  3. Resample: `python execution/resample_m1_to_higher.py --input data/raw/EURUSD_M1.csv --timeframe H1`

## Usage in Backtesting

### Extend MT5 data automatically:
```python
client = MT5Client()
client.connect()

# Get MT5 data extended with historical CSV
df = client.get_price_data("EURUSD", "H1", count=5000, extend_with_historical=True)
```

### Use historical data only (no MT5 needed):
```python
df = client.get_historical_only("EURUSD", "H1")
```

### Direct loader access:
```python
from DiscoveryEngine.bridge.historical_data_loader import HistoricalDataLoader

loader = HistoricalDataLoader("data/historical")
df = loader.load_csv("EURUSD", "H1")
print(loader.list_available())  # See what's loaded
```

## File Format

CSV files should have these columns (order flexible):
```
time,open,high,low,close,tick_volume,spread,real_volume
2010-01-04 00:00:00,1.43125,1.43250,1.43100,1.43200,1234,2,0
```

The loader auto-detects common formats including Dukascopy and HistData variations.
