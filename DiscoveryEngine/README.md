# Discovery Engine

High-speed NNFX Strategy Discovery System using Python + ZeroMQ + MT5

## Architecture

- **Python (Orchestrator)**: Master control, strategy filtering, statistics
- **MT5 (Worker)**: Indicator loading, buffer data retrieval
- **ZeroMQ (Bridge)**: High-performance messaging layer

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Install MT5 ZeroMQ Server EA (see MT5 setup instructions)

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

## Output

- **SQLite Database**: `database/results.sqlite` - All tested strategies
- **JSON Candidates**: `database/candidates.json` - Passing strategies only

## Workflow

1. Connect to MT5 via ZeroMQ
2. Fetch price data
3. Test all Trigger + Confirmation combinations
4. Calculate vectorized statistics
5. Filter by win rate and edge score
6. Save results to database and JSON
