# Execution Script Index

> **Rule:** Check this index before creating a new script. If a script exists, reuse it.

## Discovery Engine

| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `run_discovery.py` | **UNIFIED DISCOVERY PIPELINE.** Single entry point for all NNFX discovery (4-stage: Trigger->Confirm->Baseline->Volume). Supports all categories and timeframes. | `--category crypto --timeframe H1` |
| `report_discovery_metrics.py` | Report metrics from discovery results | `--category crypto --timeframe H1` |
| `merge_candidates.py` | Merge parallel results into one DB. | `python execution/merge_candidates.py` |
| `generate_portfolios.py` | Create portfolio configs from candidates. | `python execution/generate_portfolios.py` |
| `run_optimized_portfolio.py` | Execute the generated portfolios. | `python execution/run_optimized_portfolio.py` |
| `preview_status.py` | Check scan progress/results. | `python execution/preview_status.py` |

## Strategy Factory

| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `run_strategy_factory.py` | **COMPLETE WORKFLOW.** Discovery->Backtest->Filter->Deploy | `--input volume_analysis_H1.json --timeframe H1` |
| `convert_discovery_to_strategies.py` | Convert discovery results to Strategy Factory format | `--timeframe H1 --source stage4` |
| `generate_portfolio_from_candidates.py` | Generate portfolio JSON from candidates | `--input candidates.json --output portfolio.json` |
| `run_portfolio_backtest.py` | Run backtest on a specific portfolio file | `--portfolio Spot_FX_Tier1_H1.json` |
| `filter_backtest_results.py` | Filter portfolio based on backtest metrics | `--results results.json --portfolio portfolio.json` |

## Analysis

| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `show_discovery_results.py` | View summary of discovery runs. | `--days 7` |
| `analyze_test_coverage.py` | Check code test coverage. | `python execution/analyze_test_coverage.py` |
| `analyze_strategy_with_ai.py` | **AI-POWERED ANALYSIS.** Analyze trading strategies using Claude AI for pattern recognition, performance insights, and optimization recommendations. | `--strategy <strategy_file> --output analysis.json` |

## Portfolio

| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `run_portfolio_parallel.py` | **PARALLEL MODE.** Run single TF backtest. | `--timeframe H1` |
| `merge_portfolio_results.py` | Merge parallel backtest reports. | `python execution/merge_portfolio_results.py` |
| `portfolio_executor.py` | Run the live portfolio execution logic. | `--live` |
| `extract_portfolio_strategy.py` | Extract specific subset for deployment. | `--output ./deploy/` |

## Environment Management

| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `switch_environment.py` | Switch between Local/FTMO VPS symbol config | `--env local` or `--env ftmo_vps` |
| `env_config.json` | Persistent environment configuration | (config file, not executable) |
| `symbol_config.py` | Environment-based symbol suffix (.sim) | `from execution.symbol_config import get_symbol` |

## Foundation & Utilities

| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `health_check.py` | Verify system health (NET, MT5, Files) | `python execution/health_check.py` |
| `logger.py` | Standard logging module (Import only) | `from execution.logger import setup_logger` |

## Historical Data

| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `resample_m1_to_higher.py` | Resample M1 CSV data to H1/H4/D1 | `--input data/raw/EURUSD_M1.csv --timeframe H1` |

## Performance Tracking

| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `backfill_performance_db.py` | **PERFORMANCE DATABASE BACKFILL.** Import historical backtest results into the performance tracking database. | `--input backtest_results.json --category crypto --timeframe H1` |
| `show_strategy_performance.py` | **PERFORMANCE ANALYTICS.** Query and display strategy performance statistics from the database with filtering and ranking capabilities. | `--category crypto --timeframe H1 --sort-by total_profit --limit 10` |

---

## Archived/Deprecated Scripts

Legacy discovery scripts have been moved to `archive/deprecated_discovery/`. All functionality has been unified into `run_discovery.py`.

---
*Last Updated: 2026-01-27*
