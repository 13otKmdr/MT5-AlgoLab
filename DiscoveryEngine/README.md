# Discovery Engine

High-speed NNFX Strategy Discovery System using Python + MT5

## Architecture

- **Python (Orchestrator)**: Master control, strategy filtering, statistics
- **MT5 (Worker)**: Indicator loading, buffer data retrieval


## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```



3. Configure strategies in `config/strategies.json`

## Usage

```python
from main import DiscoveryEngine

engine = DiscoveryEngine("config/strategies.json")
engine.run_discovery(symbol="EURUSD", timeframe="H1", data_count=1000)
```

## Configuration

Edit `config/strategies.json` to customize:
- MT5 connection settings
- Trigger indicators and parameters
- Confirmation indicators and parameters
- Filter thresholds (win rate, edge score)

### Custom Indicators

You can extend the built-in indicator library with your own custom Python indicators. Custom indicators are automatically discovered from `~/.mt5algolab/indicators/` and appear alongside built-in indicators in discovery results.

**Setup:**
1. Create custom indicators in `~/.mt5algolab/indicators/`
2. Follow the template in `templates/custom_indicator_template.py`
3. Indicators are automatically loaded during discovery

📖 **[See Custom Indicators Guide](../docs/CUSTOM_INDICATORS.md)** for detailed instructions.

## Output

- **SQLite Database**: `database/results.sqlite` - All tested strategies
- **JSON Candidates**: `database/candidates.json` - Passing strategies only

## Workflow

1. Connect to MT5

2. Fetch price data
3. Test all Trigger + Confirmation combinations
4. Calculate vectorized statistics
5. Filter by win rate and edge score
6. Save results to database and JSON
