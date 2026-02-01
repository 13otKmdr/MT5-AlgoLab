# News Calendar Integration

This module integrates economic calendar data to identify high-impact news events for filtering trades during volatile periods. NNFX methodology specifically avoids trading during news events to improve strategy reliability.

## Directory Structure

```
data/news/
├── economic_calendar.csv          # Primary calendar data file
└── README.md                      # This file

DiscoveryEngine/bridge/
└── news_calendar_loader.py        # Calendar data loader and query API

execution/
└── download_news_calendar.py      # Download and validation tool

tests/
└── test_news_calendar_loader.py   # Integration tests
```

## Data Sources

### Option 1: ForexFactory (Recommended - Manual)
- **URL:** https://www.forexfactory.com/calendar.php
- **Coverage:** Global economic events by currency
- **Formats:** Browser-based (requires export/script)
- **How to use:**
  1. Visit ForexFactory calendar
  2. Use browser extension or script to export data
  3. Save as: `data/news/economic_calendar.csv`

### Option 2: Investing.com (Manual)
- **URL:** https://www.investing.com/economic-calendar/
- **Coverage:** Comprehensive economic calendar
- **Formats:** Export or scrape data
- **How to use:**
  1. Select desired date range
  2. Export or scrape calendar data
  3. Save as: `data/news/economic_calendar.csv`

### Option 3: Sample Data (Testing)
Generate sample calendar for testing:
```bash
python execution/download_news_calendar.py --source sample
```

### Option 4: API Download (Future Feature)
API integration planned for automated downloads:
```bash
python execution/download_news_calendar.py \
  --source api --api-source economic \
  --start-date 2020-01-01 --end-date 2024-12-31
```

## CSV Format Requirements

Economic calendar CSV files should have these columns:

### Required Columns:
```
time          - Event time (YYYY-MM-DD HH:MM:SS)
event         - Event name/description
currency      - Currency code (USD, EUR, GBP, etc.)
impact        - Impact level (High, Medium, Low)
```

### Optional Columns:
```
actual        - Actual released value
forecast      - Expected/forecast value
previous      - Previous release value
```

### Example CSV:
```csv
time,event,currency,impact,actual,forecast,previous
2024-01-15 14:30:00,US Non-Farm Payrolls,USD,High,353000,180000,216000
2024-01-16 10:00:00,EU GDP Growth Rate,EUR,High,0.1,0.2,0.0
2024-01-17 09:30:00,UK CPI y/y,GBP,High,4.0,4.2,3.9
2024-01-18 08:30:00,JP Trade Balance,JPY,Medium,-150,-100,-200
```

**Note:** The loader auto-detects common column name variations (e.g., `datetime` → `time`, `importance` → `impact`).

## Usage in Backtesting

### Basic Calendar Loading

```python
from DiscoveryEngine.bridge.news_calendar_loader import NewsCalendarLoader

# Initialize loader
loader = NewsCalendarLoader("data/news")

# Load all calendar events
df = loader.load_calendar()

# Get date range
start, end = loader.get_date_range()
print(f"Calendar: {start} to {end}")

# List available currencies
currencies = loader.list_currencies()
print(f"Currencies: {currencies}")

# Get event counts by impact
counts = loader.get_event_count()
print(f"Impact distribution: {counts}")
```

### Query Events by Date Range

```python
from datetime import datetime

# Get events for specific date range
events = loader.get_events_for_date_range(
    start_date=datetime(2024, 1, 1),
    end_date=datetime(2024, 1, 31),
    currencies=['USD', 'EUR'],
    impact_levels=['High']
)

print(f"Found {len(events)} high-impact USD/EUR events")
```

### Check for News Events

```python
from datetime import datetime

# Check if there's a news event within time window
has_news = loader.has_news_event(
    timestamp=datetime(2024, 1, 15, 14, 30),
    window_hours_before=2,
    window_hours_after=2,
    currencies=['USD'],
    impact_levels=['High', 'Medium']
)

if has_news:
    print("News event detected - avoid trade")
```

### Get Events in Time Window

```python
# Get all events within a time window
events_in_window = loader.get_news_events_in_window(
    timestamp=datetime(2024, 1, 15, 14, 30),
    window_hours_before=1,
    window_hours_after=1,
    currencies=['USD'],
    impact_levels=['High']
)

for _, event in events_in_window.iterrows():
    print(f"{event['time']} | {event['event']} | {event['impact']}")
```

## Configuration in Discovery

Enable news filtering in discovery configuration JSON:

```json
{
  "description": "Discovery with News Filter",
  "symbols": ["EURUSD", "GBPUSD", "USDJPY"],
  "timeframe": "H1",

  "news_filter": {
    "enabled": true,
    "hours_before": 2,
    "hours_after": 2,
    "impact_levels": ["High", "Medium"]
  }
}
```

### Configuration Parameters:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `enabled` | boolean | false | Enable/disable news filtering |
| `hours_before` | integer | 2 | Hours before event to avoid trades |
| `hours_after` | integer | 2 | Hours after event to avoid trades |
| `impact_levels` | array | `["High"]` | Impact levels to filter |

## Usage in Strategy Factory

### Enable News Filter in Backtesting

```python
from StrategyFactory.backtesting.engine import BacktestEngine
from DiscoveryEngine.bridge.news_calendar_loader import NewsCalendarLoader

# Initialize with news filter
engine = BacktestEngine(
    initial_balance=10000,
    news_filter_enabled=True,
    news_hours_before=2,
    news_hours_after=2,
    news_impact_filter=['High']
)

# Run backtest with news filtering
results = engine.run_backtest(
    symbol="EURUSD",
    timeframe="H1",
    start_date=datetime(2024, 1, 1),
    end_date=datetime(2024, 12, 31)
)

# Compare with and without news filter
print(f"Trades (filtered): {len(results['trades'])}")
print(f"Win rate: {results['win_rate']:.2%}")
```

### Compare Performance With/Without News Filter

```python
# Run with news filter
engine_with_filter = BacktestEngine(
    initial_balance=10000,
    news_filter_enabled=True,
    news_hours_before=2,
    news_hours_after=2,
    news_impact_filter=['High']
)
results_with = engine_with_filter.run_backtest(...)

# Run without news filter
engine_without = BacktestEngine(
    initial_balance=10000,
    news_filter_enabled=False
)
results_without = engine_without.run_backtest(...)

# Compare
print(f"With filter: {results_with['win_rate']:.2%} win rate")
print(f"Without filter: {results_without['win_rate']:.2%} win rate")
```

## Download and Validation

### Show Download Instructions

```bash
python execution/download_news_calendar.py --source instructions
```

### Validate Existing Calendar File

```bash
python execution/download_news_calendar.py \
  --source csv \
  --input my_calendar.csv \
  --output data/news/economic_calendar.csv
```

This validates the CSV format and shows statistics:
- Total event count
- Date range
- Currencies covered
- Impact distribution

### Create Sample Calendar

```bash
python execution/download_news_calendar.py --source sample
```

Creates a test calendar with sample events including:
- US Non-Farm Payrolls (High impact)
- FOMC Interest Rate Decisions (High impact)
- ECB/BoJ/BoE rate decisions (High/Medium impact)
- CPI, GDP, PMI releases (High/Medium impact)

## Testing

### Run Integration Tests

```bash
# Run all tests
python tests/test_news_calendar_loader.py

# Or use pytest
pytest tests/test_news_calendar_loader.py -v
```

### Test Coverage

1. **Calendar Loading** - Verifies CSV parsing and data integrity
2. **Event Lookup** - Tests date range queries and event retrieval
3. **Time Window Filtering** - Validates has_news_event() and get_news_events_in_window()
4. **Impact Level Filtering** - Tests filtering by impact (High/Medium/Low)

## NNFX Methodology Compliance

### Why Filter News Events?

NNFX (No Nonsense Forex) methodology avoids trading during news events because:
1. **Unpredictable Volatility** - Spreads widen and slippage increases
2. **Technical Breakdown** - Price action ignores technical levels
3. **Reduced Edge** - Strategy signals become less reliable
4. **Execution Risk** - Orders may not fill at expected prices

### Recommended Settings

For NNFX compliance, use these settings:

```json
{
  "news_filter": {
    "enabled": true,
    "hours_before": 2,
    "hours_after": 2,
    "impact_levels": ["High"]
  }
}
```

**Conservative approach** (stricter filtering):
```json
{
  "news_filter": {
    "enabled": true,
    "hours_before": 4,
    "hours_after": 2,
    "impact_levels": ["High", "Medium"]
  }
}
```

## Performance Impact

### Benefits:
- **Improved Win Rate** - Avoiding volatile periods increases reliability
- **Reduced Drawdown** - Fewer large losses from news spikes
- **Realistic Expectations** - Matches live trading conditions better

### Trade-offs:
- **Fewer Trades** - Reduced opportunity count
- **Backtest Speed** - Additional calendar queries (minimal overhead)
- **Data Dependency** - Requires economic calendar data

## Troubleshooting

### Issue: Calendar Not Loading

**Symptoms:** Empty DataFrame, missing events
**Solutions:**
1. Verify CSV file exists at `data/news/economic_calendar.csv`
2. Check required columns: `time`, `event`, `currency`, `impact`
3. Validate date format: `YYYY-MM-DD HH:MM:SS`
4. Run validation: `python execution/download_news_calendar.py --source csv --input <path>`

### Issue: Events Not Detected

**Symptoms:** Trades not filtered despite news events
**Solutions:**
1. Check time zone - calendar times should match MT5 server time
2. Verify currency codes match (e.g., `USD` not `US Dollar`)
3. Confirm impact levels match exactly (`High`, not `high`)
4. Test with sample data: `python execution/download_news_calendar.py --source sample`

### Issue: Time Zone Mismatches

**Symptoms:** Events detected at wrong times
**Solutions:**
1. The loader auto-converts timezone-aware timestamps to naive
2. Ensure calendar data uses MT5 server time zone (typically UTC)
3. Check for DST transitions if using manual data

## API Reference

### NewsCalendarLoader Class

#### Constructor
```python
NewsCalendarLoader(data_dir: str = "data/news")
```

#### Methods

**load_calendar(force_reload: bool = False) -> pd.DataFrame**
- Load economic calendar from CSV
- Returns: DataFrame with all events

**get_events_for_date_range(...) -> pd.DataFrame**
- Query events by date range, currencies, impact levels
- Parameters:
  - `start_date: Optional[datetime]`
  - `end_date: Optional[datetime]`
  - `currencies: Optional[List[str]]`
  - `impact_levels: Optional[List[str]]`

**has_news_event(...) -> bool**
- Check if news event exists within time window
- Parameters:
  - `timestamp: datetime`
  - `window_hours_before: int = 2`
  - `window_hours_after: int = 2`
  - `currencies: Optional[List[str]] = None`
  - `impact_levels: Optional[List[str]] = None`

**get_news_events_in_window(...) -> pd.DataFrame**
- Get all events within time window
- Parameters: same as `has_news_event()`

**get_date_range() -> Optional[tuple]**
- Get available date range (min_time, max_time)

**list_currencies() -> List[str]**
- List all unique currency codes in calendar

**get_event_count(impact_level: Optional[str] = None) -> Dict[str, int]**
- Count events by impact level

## Best Practices

1. **Use High-Impact Only** - Focus on High impact events for stricter filtering
2. **Match Time Zones** - Ensure calendar data matches MT5 server time
3. **Update Regularly** - Refresh calendar data monthly for accurate filtering
4. **Test Both Ways** - Compare results with and without filter to validate benefit
5. **Adjust Windows** - Fine-tune `hours_before/after` based on symbol volatility

## See Also

- **Directives:** `directives/discovery_engine_master_directive.md`
- **Data Setup:** `data/README.md` (historical data loading)
- **Testing:** `tests/test_news_calendar_loader.py`
- **Download Tool:** `execution/download_news_calendar.py`
