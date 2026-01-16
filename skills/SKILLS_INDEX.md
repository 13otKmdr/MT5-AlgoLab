# Skills Index

This index serves as a registry of all available specialized skills for the NNFX-Strategy project. Agents should consult this list to understand their capabilities.

## 🛠️ Core Skills

| Skill Name | Description | When to Use |
| :--- | :--- | :--- |
| **[`discovery-engine`](discovery-engine/SKILL.md)** | Orchestrates the NNFX strategy discovery process using MetaTrader5 Python package. | Use when you need to run the Discovery Engine, validate strategies, or find new trading candidates. |
| **[`mt5-discovery-worker`](mt5-discovery-worker/SKILL.md)** | Manages MT5 terminal setup for Discovery Engine. | Use when setting up the MT5 terminal or troubleshooting connection issues. |
| **[`add-strategy`](add-strategy/SKILL.md)** | Guides configuration of `strategies.json`. | Use when adding new indicators, triggers, or confirmations to the search space. |
| **[`debug-system`](debug-system/SKILL.md)** | Formal troubleshooting protocols. | Use when the system fails to connect, returns no data, or crashes. |

## 🔍 Validation Skills (Implicit)

While not separate folders, these scripts are critical "skills" the agent must master:

| Script | Purpose | Command |
| :--- | :--- | :--- |
| **`health_check.py`** | Verifies MT5 connectivity and data flow. | `python DiscoveryEngine/health_check.py` |
| **`run_tests.py`** | Verifies logic layer integrity. | `python DiscoveryEngine/run_tests.py` |

## 🔗 Directives Mapping

| Goal | Relevant Directive |
| :--- | :--- |
| **Validate System** | [`directives/system_validation_master.md`](../directives/system_validation_master.md) |
| **Modify Discovery Logic** | [`directives/discovery_engine_master_directive.md`](../directives/discovery_engine_master_directive.md) |
