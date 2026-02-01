# Strategy Monitoring Dashboard

Web-based real-time dashboard for monitoring live trading strategy performance. Displays account metrics, open positions, daily P&L, and compliance indicators without needing the MT5 terminal open.

## Requirements

- Python 3.9+
- MetaTrader 5 Terminal (must be running for live data)
- Flask (included in `dashboard/lib/`)
- Dependencies are bundled in `dashboard/lib/` - no pip install required

## Architecture

```
┌─────────────────┐
│  MT5 Terminal   │
│  (Trading Data) │
└────────┬────────┘
         │
         │ mt5_data_fetcher.py
         │ - Polls MT5 every 5s
         │ - fetch_metrics(), fetch_positions()
         │
         ▼
┌─────────────────┐
│ Data Collector  │
│  (collector.py) │
│                 │
│ - Background    │
│   service       │
│ - Updates       │
│   state.json    │
└────────┬────────┘
         │
         │ JSON state file
         │
         ▼
┌─────────────────┐
│  Flask API      │
│   (routes.py)   │
│                 │
│ - /api/account  │
│ - /api/positions│
│ - /api/compliance│
└────────┬────────┘
         │
         │ REST API
         │
         ▼
┌─────────────────┐
│  Dashboard UI   │
│  (index.html)   │
│                 │
│ - Auto-refresh  │
│   every 5s      │
│ - Mobile        │
│   responsive    │
└─────────────────┘
```

### Components

| Component | File | Purpose |
|-----------|------|---------|
| **Flask API** | `app.py`, `routes.py` | REST API endpoints serving metrics data |
| **Data Collector** | `collector.py` | Background service polling MT5 for data |
| **MT5 Fetcher** | `mt5_data_fetcher.py` | MT5 terminal communication layer |
| **Data Models** | `models.py` | AccountMetrics, Position, ComplianceMetrics |
| **Frontend** | `templates/index.html`, `static/` | Web UI with auto-refresh |
| **Runner** | `run_dashboard.py` | Launches collector + API together |
| **Config** | `config.json` | Dashboard settings (port, polling interval, limits) |

---

## Quick Start

### 1. Start MT5 Terminal

**CRITICAL:** MT5 terminal must be running before starting the dashboard.

```bash
# Launch MT5 terminal manually, then verify connection:
python -c "import MetaTrader5 as mt5; print('Connected' if mt5.initialize() else 'Failed')"
```

Expected output: `Connected`

### 2. Start the Dashboard

The dashboard runner launches both the data collector and Flask API together:

```bash
python dashboard/run_dashboard.py
```

**Options:**
- `--config PATH` - Use custom config file (default: `dashboard/config.json`)
- `--test` - Run in test mode (starts, verifies, exits after 3 seconds)
- `--log-level LEVEL` - Set logging level: DEBUG, INFO, WARNING, ERROR

**Expected output:**
```
============================================================
DASHBOARD STARTED
============================================================
API Endpoint: http://localhost:8080/
Collector Polling: 5s
Press Ctrl+C to stop
============================================================
```

### 3. Open Dashboard

Open your browser to: **http://localhost:8080/**

The dashboard auto-refreshes every 5 seconds with live data.

### 4. Stop the Dashboard

Press `Ctrl+C` to gracefully stop both the collector and API.

---

## Configuration

Edit `dashboard/config.json` to customize settings:

```json
{
    "host": "localhost",
    "port": 8080,
    "debug": false,
    "polling_interval": 5,
    "log_level": "INFO",
    "mt5_timeout": 30,
    "state_file": "dashboard/state.json",
    "compliance": {
        "max_daily_drawdown": 5.0,
        "max_total_drawdown": 10.0
    }
}
```

### Configuration Options

| Setting | Description | Default |
|---------|-------------|---------|
| `host` | API server bind address | `localhost` |
| `port` | API server port | `8080` |
| `polling_interval` | Seconds between MT5 data fetches | `5` |
| `mt5_timeout` | MT5 operation timeout (seconds) | `30` |
| `compliance.max_daily_drawdown` | Daily drawdown limit (%) | `5.0` |
| `compliance.max_total_drawdown` | Total drawdown limit (%) | `10.0` |

---

## API Endpoints

The dashboard exposes REST API endpoints for programmatic access:

### Health Check

```bash
curl http://localhost:8080/api/health
```

**Response:**
```json
{
    "status": "healthy",
    "mt5_connected": true,
    "collector_running": true,
    "last_update": "2026-02-01T10:30:45.123456"
}
```

**Status values:**
- `healthy` - MT5 connected, data updating within 30 seconds
- `degraded` - Collector running, but MT5 data stale (>30s old)
- `unhealthy` - Collector not running or critical error

### Account Metrics

```bash
curl http://localhost:8080/api/account
```

**Response:**
```json
{
    "balance": 10000.0,
    "equity": 10050.0,
    "margin": 500.0,
    "margin_free": 9500.0,
    "margin_level": 2010.0,
    "profit": 50.0,
    "daily_pnl": 25.0,
    "daily_drawdown_pct": 0.25,
    "total_drawdown_pct": 0.5,
    "open_positions_count": 2,
    "last_update": "2026-02-01T10:30:45"
}
```

### Open Positions

```bash
curl http://localhost:8080/api/positions
```

**Response:**
```json
[
    {
        "ticket": 123456,
        "symbol": "EURUSD",
        "type": "BUY",
        "volume": 0.1,
        "price_open": 1.0850,
        "price_current": 1.0870,
        "profit": 20.0,
        "comment": "Strategy-A"
    },
    {
        "ticket": 123457,
        "symbol": "GBPUSD",
        "type": "SELL",
        "volume": 0.1,
        "price_open": 1.2650,
        "price_current": 1.2630,
        "profit": 20.0,
        "comment": "Strategy-B"
    }
]
```

### Compliance Metrics

```bash
curl http://localhost:8080/api/compliance
```

**Response:**
```json
{
    "daily_loss_pct": 0.25,
    "max_drawdown_pct": 0.5,
    "daily_loss_limit": 5.0,
    "max_drawdown_limit": 10.0,
    "status": "COMPLIANT",
    "last_update": "2026-02-01T10:30:45"
}
```

**Status values:**
- `COMPLIANT` - Within all limits
- `WARNING` - Approaching limits (>80% of limit)
- `VIOLATION` - Exceeded limit

---

## Features

### Real-Time Metrics
- **Account Overview:** Balance, equity, margin, profit
- **Daily P&L:** Today's profit/loss with percentage
- **Drawdown Tracking:** Daily and total drawdown with visual indicators
- **Open Positions:** Live table with all active trades

### Compliance Monitoring
- FTMO-style daily drawdown limit (default: 5%)
- Max total drawdown limit (default: 10%)
- Color-coded status indicators:
  - 🟢 Green - Compliant (<50% of limit)
  - 🟡 Yellow - Warning (50-80% of limit)
  - 🔴 Red - Critical (>80% of limit)

### Graceful Degradation
When MT5 is not connected:
- Dashboard shows "MT5 not connected" warning banner
- API returns default/placeholder values (zeros, "--")
- Frontend continues polling and auto-recovers when MT5 reconnects
- No crashes or errors - collector continues polling

### Mobile-Responsive Design
- Automatically adapts to tablets and mobile devices
- Horizontal scrolling for positions table on small screens
- Touch-friendly interface

---

## Troubleshooting

### Dashboard won't start

**Problem:** `ImportError: No module named 'flask'`

**Solution:** Dependencies are bundled in `dashboard/lib/`. Ensure you're running from the project root:
```bash
cd /path/to/MT5-AlgoLab
python dashboard/run_dashboard.py
```

### MT5 not connected

**Problem:** Dashboard shows "MT5 not connected" banner

**Solutions:**
1. Verify MT5 terminal is running
2. Check MT5 terminal is logged into your trading account
3. Test MT5 connection manually:
   ```bash
   python -c "import MetaTrader5 as mt5; print(mt5.initialize())"
   ```
4. Check `dashboard/dashboard.log` for detailed errors

### Data not refreshing

**Problem:** Metrics displayed are old/stale

**Solutions:**
1. Check collector is running (process should be visible in Task Manager)
2. Verify polling interval in `config.json` (default: 5 seconds)
3. Check logs: `tail -f dashboard/dashboard.log`
4. Restart dashboard:
   ```bash
   # Press Ctrl+C to stop, then:
   python dashboard/run_dashboard.py
   ```

### Port already in use

**Problem:** `Address already in use` error

**Solution:** Another process is using port 8080. Either:
1. Stop the other process
2. Change the port in `config.json`:
   ```json
   {
       "port": 8081
   }
   ```

### Permission denied writing state file

**Problem:** Collector fails to write `dashboard/state.json`

**Solution:** Ensure the dashboard directory is writable:
```bash
chmod +w dashboard/
```

---

## Verification and Testing

### Quick Health Check

Test all API endpoints:

```bash
# Health check
curl http://localhost:8080/api/health

# Account metrics
curl http://localhost:8080/api/account

# Positions
curl http://localhost:8080/api/positions

# Compliance
curl http://localhost:8080/api/compliance
```

All should return HTTP 200 with valid JSON.

### End-to-End Verification

Run the automated verification script:

```bash
python dashboard/verify_e2e.py
```

This verifies:
- Dashboard files present
- Dashboard starts successfully
- API endpoints respond correctly
- State persistence works
- Frontend renders properly
- MT5 connection status
- Data refresh mechanism

### Graceful Degradation Test

Test dashboard behavior without MT5:

```bash
# Stop MT5 terminal
# Start dashboard (should show "MT5 not connected")
python dashboard/run_dashboard.py

# Start MT5 terminal
# Dashboard should auto-recover (may take 10-15 seconds)
```

See `dashboard/GRACEFUL_DEGRADATION_VERIFICATION.md` for detailed test results.

---

## File Structure

```
dashboard/
├── README.md                          # This file
├── app.py                             # Flask application factory
├── routes.py                          # REST API endpoints
├── models.py                          # Data models (AccountMetrics, Position, etc.)
├── collector.py                       # Background data collector service
├── mt5_data_fetcher.py                # MT5 communication layer
├── run_dashboard.py                   # Main entry point (starts collector + API)
├── config.json                        # Configuration settings
├── state.json                         # Runtime state (auto-generated, DO NOT EDIT)
├── dashboard.log                      # Application logs (auto-generated)
│
├── templates/
│   └── index.html                     # Dashboard HTML template
│
├── static/
│   ├── css/
│   │   └── dashboard.css              # Dashboard styles
│   └── js/
│       └── dashboard.js               # Frontend logic (auto-refresh, API calls)
│
├── lib/                               # Bundled Python dependencies
│   ├── flask/
│   ├── werkzeug/
│   └── ... (other dependencies)
│
└── verification/                      # Verification documentation
    ├── verify_e2e.py                  # End-to-end test script
    ├── test_graceful_degradation.py   # Graceful degradation tests
    ├── E2E_VERIFICATION_SUMMARY.md    # E2E test results
    └── GRACEFUL_DEGRADATION_VERIFICATION.md
```

---

## Advanced Usage

### Running Components Separately

For debugging, you can run the collector and API separately:

**Collector only:**
```bash
python dashboard/collector.py --config dashboard/config.json
```

**API only:**
```bash
python dashboard/app.py
```

### Custom Configuration

Use multiple configs for different environments:

```bash
# Development
python dashboard/run_dashboard.py --config dashboard/config-dev.json

# Production
python dashboard/run_dashboard.py --config dashboard/config-prod.json
```

### Integration with Live Trading

The dashboard integrates with the live trading system:

1. Start live trading: `python live/run_live_trading.py`
2. Start dashboard: `python dashboard/run_dashboard.py`
3. Dashboard will show metrics from the live trading account

---

## Production Considerations

### Security
- Dashboard binds to `localhost` by default - not accessible from external network
- For remote access, configure `host` to `0.0.0.0` and use a reverse proxy (nginx) with authentication
- Never expose MT5 account details in logs

### Performance
- Default polling interval is 5 seconds - reduce for less frequent updates (saves CPU)
- State file writes are atomic - safe for concurrent reads
- Dashboard uses bundled dependencies - no network pip installs

### Monitoring
- Logs written to `dashboard/dashboard.log` - rotate regularly
- Monitor log file size: `ls -lh dashboard/dashboard.log`
- Check collector cycles in state.json: `jq '.collector_status.cycles_completed' dashboard/state.json`

---

## Related Documentation

- `CLAUDE.md` - Main project documentation
- `directives/production_build_requirements.md` - Production deployment checklist
- `live/README.md` - Live trading system documentation
- `execution/INDEX.md` - Script catalog and reference

---

## Support and Contributing

For issues or questions:
1. Check `dashboard/dashboard.log` for error details
2. Review verification documentation in `dashboard/*.md` files
3. Consult troubleshooting section above
4. Check main `CLAUDE.md` for system-wide guidance

---

**Last Updated:** 2026-02-01
**Version:** 1.0.0
**Status:** Production Ready ✅
