# Skills Index

This index serves as a registry of all available specialized skills for the NNFX-Strategy project. Agents should consult this list to understand their capabilities.

## Core Skills

| Skill Name | Description | When to Use |
| :--- | :--- | :--- |
| **[`discovery-engine`](discovery-engine/SKILL.md)** | Orchestrates the NNFX strategy discovery process using MetaTrader5 Python package. | Use when you need to run the Discovery Engine, validate strategies, or find new trading candidates. |
| **[`mt5-discovery-worker`](mt5-discovery-worker/SKILL.md)** | Manages MT5 terminal setup for Discovery Engine. | Use when setting up the MT5 terminal or troubleshooting connection issues. |
| **[`add-strategy`](add-strategy/SKILL.md)** | Guides configuration of `strategies.json`. | Use when adding new indicators, triggers, or confirmations to the search space. |
| **[`debug-system`](debug-system/SKILL.md)** | Formal troubleshooting protocols. | Use when the system fails to connect, returns no data, or crashes. |

## System Validation Skills

| Skill Name | Description | When to Use |
| :--- | :--- | :--- |
| **[`system-validation`](system-validation/SKILL.md)** | Deterministic verification sequence for system integrity. | Use before running discovery campaigns to verify MT5 connectivity and logic. |
| **[`verify-system`](verify-system/SKILL.md)** | Quick system integrity verification. | Use for rapid health checks of connectivity and logic tests. |
| **[`setup-environment`](setup-environment/SKILL.md)** | Setup Python environment for Discovery Engine. | Use when first setting up the project or after pulling updates. |

## Discovery Pipeline Skills

| Skill Name | Description | When to Use |
| :--- | :--- | :--- |
| **[`run-discovery`](run-discovery/SKILL.md)** | Run Discovery Engine in parallel mode. | Use to run full 4-stage discovery across H1, H4, D1 timeframes. |
| **[`deep-discovery`](deep-discovery/SKILL.md)** | Deep brute-force discovery scan. | Use when testing all indicators on a single symbol. |
| **[`multiframe-analysis`](multiframe-analysis/SKILL.md)** | Multi-timeframe analysis (M5 to D1). | Use to find the optimal timeframe for a strategy. |
| **[`forex-majors-pipeline`](forex-majors-pipeline/SKILL.md)** | Full end-to-end pipeline automation. | Use for one-button portfolio generation from discovery to backtest. |

## FTMO Category Discovery Skills

| Skill Name | Description | When to Use |
| :--- | :--- | :--- |
| **[`ftmo-discovery`](ftmo-discovery/SKILL.md)** | Run FTMO 7-category discovery pipeline. | Use as the master workflow for all FTMO asset categories. |
| **[`discovery-crypto`](discovery-crypto/SKILL.md)** | Crypto discovery (BTCF26). | Use for crypto-specific discovery campaigns. |
| **[`discovery-commodities`](discovery-commodities/SKILL.md)** | Commodities discovery (Gold, Oil). | Use for commodities-specific discovery campaigns. |
| **[`discovery-indices`](discovery-indices/SKILL.md)** | Indices discovery (US500, US100, US30). | Use for indices-specific discovery campaigns. |
| **[`discovery-spot-fx-tier1`](discovery-spot-fx-tier1/SKILL.md)** | Spot FX Tier 1 (16 major pairs). | Use for major forex pairs discovery. |
| **[`discovery-spot-fx-tier2`](discovery-spot-fx-tier2/SKILL.md)** | Spot FX Tier 2 (20 JPY/GBP pairs). | Use for JPY and GBP crosses discovery. |
| **[`discovery-spot-fx-tier3`](discovery-spot-fx-tier3/SKILL.md)** | Spot FX Tier 3 (exotic pairs). | Use for exotic pairs discovery. |
| **[`discovery-spot-fx-tier4`](discovery-spot-fx-tier4/SKILL.md)** | Spot FX Tier 4 (USDMXN). | Use for USDMXN discovery. |

## Strategy & Portfolio Skills

| Skill Name | Description | When to Use |
| :--- | :--- | :--- |
| **[`strategy-rules`](strategy-rules/SKILL.md)** | NNFX strategy rules reference. | Use when implementing or reviewing NNFX entry/exit rules. |
| **[`run-optimization`](run-optimization/SKILL.md)** | Run strategy optimization with grid search. | Use when fine-tuning strategy parameters. |
| **[`stress-test`](stress-test/SKILL.md)** | Run strategy stress tests. | Use to verify strategy robustness across asset classes. |
| **[`portfolio-simulation`](portfolio-simulation/SKILL.md)** | Simulate portfolio across 28 pairs. | Use for multi-pair portfolio testing with currency exposure limits. |

## Environment & Configuration Skills

| Skill Name | Description | When to Use |
| :--- | :--- | :--- |
| **[`environment-switching`](environment-switching/SKILL.md)** | Switch between Local and FTMO VPS environments. | Use when deploying to VPS or returning to local development. |
| **[`switch-environment`](switch-environment/SKILL.md)** | Interactive environment switch workflow. | Use for guided environment switching with verification. |
| **[`timeframe-scaling`](timeframe-scaling/SKILL.md)** | Automatic timeframe parameter scaling. | Use when creating configs for different timeframes. |
| **[`production-build`](production-build/SKILL.md)** | Production build requirements. | Use when packaging standalone production bots. |

## Architecture & Development Skills

| Skill Name | Description | When to Use |
| :--- | :--- | :--- |
| **[`python-core`](python-core/SKILL.md)** | Python Logic Core development. | Use when building or maintaining the MT5 Bridge and Stacking Logic. |
| **[`data-pipeline`](data-pipeline/SKILL.md)** | Input/Output pipeline development. | Use when working on strategy loading or result storage. |
| **[`architecture-learnings`](architecture-learnings/SKILL.md)** | System architecture learnings. | Use when encountering import errors or architectural issues. |
| **[`initiate-doe`](initiate-doe/SKILL.md)** | Initialize DOE architecture on VPS. | Use when setting up a new VPS deployment. |

## Template Skills

| Skill Name | Description | When to Use |
| :--- | :--- | :--- |
| **[`discovery-template`](discovery-template/SKILL.md)** | Template for Discovery missions. | Use when creating new discovery directive documents. |
| **[`optimization-template`](optimization-template/SKILL.md)** | Template for Optimization missions. | Use when creating new optimization directive documents. |

## Warning Skills

| Skill Name | Description | When to Use |
| :--- | :--- | :--- |
| **[`rsi-exclusion`](rsi-exclusion/SKILL.md)** | Critical RSI exclusion warning. | **ALWAYS** check before adding RSI to configs. |

## Validation Scripts (Implicit Skills)

| Script | Purpose | Command |
| :--- | :--- | :--- |
| **`health_check.py`** | Verifies MT5 connectivity and data flow. | `python DiscoveryEngine/health_check.py` |
| **`run_tests.py`** | Verifies logic layer integrity. | `python DiscoveryEngine/run_tests.py` |

## Directives Mapping

| Goal | Relevant Skill |
| :--- | :--- |
| **Validate System** | [`system-validation`](system-validation/SKILL.md) |
| **Modify Discovery Logic** | [`discovery-engine`](discovery-engine/SKILL.md) |
| **Run FTMO Discovery** | [`ftmo-discovery`](ftmo-discovery/SKILL.md) |
| **Switch Environments** | [`environment-switching`](environment-switching/SKILL.md) |
| **Create Production Build** | [`production-build`](production-build/SKILL.md) |
