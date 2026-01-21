# Execution Script Index

> **Rule:** Check this index before creating a new script. If a script exists, reuse it.

## Foundation & Utilities
| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `health_check.py` | Verify system health (NET, MT5, Files) | `python execution/health_check.py` |
| `logger.py` | Standard logging module (Import only) | `from execution.logger import setup_logger` |

## Discovery Engine
| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `run_discovery.py` | **Start here.** Main entry point for discovery. | `--symbol EURUSD --timeframe H1` |
| `batch_28pair_discovery.py` | Run discovery on all 28 major pairs. | `--dry-run` |
| `run_optimization.py` | Optimize a discovered strategy. | `--strategy ./path/to/strat.json` |

## Analysis
| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `show_discovery_results.py` | View summary of discovery runs. | `--days 7` |
| `analyze_test_coverage.py` | Check code test coverage. | `python execution/analyze_test_coverage.py` |

## Portfolio
| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `portfolio_executor.py` | Run the live portfolio execution logic. | `--live` |
| `extract_portfolio_strategy.py` | Extract specific subset for deployment. | `--output ./deploy/` |

---
*Last Updated: 2026-01-21*
