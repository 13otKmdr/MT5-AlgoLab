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
| `run_pipeline.py` | **FULL AUTOMATION.** Chains Discovery->Portfolio->Factory | `--timeframe H1` |
| `merge_candidates.py` | Merge parallel results into one DB. | `python execution/merge_candidates.py` |
| `generate_portfolios.py` | Create portfolio configs from candidates. | `python execution/generate_portfolios.py` |
| `run_optimized_portfolio.py` | Execute the generated portfolios. | `python execution/run_optimized_portfolio.py` |
| `preview_status.py` | Check scan progress/results. | `python execution/preview_status.py` |

## Analysis
| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `show_discovery_results.py` | View summary of discovery runs. | `--days 7` |
| `analyze_test_coverage.py` | Check code test coverage. | `python execution/analyze_test_coverage.py` |

## Portfolio
| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `run_portfolio_parallel.py` | **PARALLEL MODE.** Run single TF backtest. | `--timeframe H1` |
| `merge_portfolio_results.py` | Merge parallel backtest reports. | `python execution/merge_portfolio_results.py` |
| `portfolio_executor.py` | Run the live portfolio execution logic. | `--live` |
| `extract_portfolio_strategy.py` | Extract specific subset for deployment. | `--output ./deploy/` |

---
*Last Updated: 2026-01-24*

## FTMO Category Discovery
| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `run_ftmo_category_discovery.py` | Run discovery for FTMO asset category | `--category crypto` |
| `symbol_config.py` | Environment-based symbol suffix (.sim) | `from execution.symbol_config import get_symbol` |

## Environment Management
| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `switch_environment.py` | Switch between Local/FTMO VPS symbol config | `--env local` or `--env ftmo_vps` |
| `env_config.json` | Persistent environment configuration | (config file, not executable) |
