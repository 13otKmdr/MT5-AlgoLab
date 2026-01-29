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

## Validation & Reporting

| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `generate_workflow_report.py` | Generate workflow-compliant JSON report from discovery + backtest | `--category crypto --timeframe H1` |
| `validate_workflow_output.py` | Validate report against workflow schema | `--file output/workflow_reports/discovery_report_crypto_H1.json` |

## Historical Data

| Script | Purpose | Usage Example |
|--------|---------|---------------|
| `resample_m1_to_higher.py` | Resample M1 CSV data to H1/H4/D1 | `--input data/raw/EURUSD_M1.csv --timeframe H1` |

---

## Archived/Deprecated Scripts

The following scripts have been moved to `archive/deprecated_discovery/`. Use `run_discovery.py` instead.

| Script | Replaced By |
|--------|-------------|
| `run_5stage_discovery.py` | `run_discovery.py` |
| `run_ftmo_category_discovery.py` | `run_discovery.py` |
| `run_pipeline.py` | `run_discovery.py` |
| `run_category_sequence.py` | `run_discovery.py` |
| `run_simplified_pipeline.py` | `run_discovery.py` |
| `run_baseline_volume_progressive.py` | `run_discovery.py` |
| `run_confirmation_progressive.py` | `run_discovery.py` |
| `deep_discovery_utils.py` | Logic absorbed into `run_discovery.py` |

---
*Last Updated: 2026-01-28*
