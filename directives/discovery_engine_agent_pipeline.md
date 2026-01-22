---
title: Agent Directive: Python Data Pipeline Developer
description: Build Inbound/Outbound Pipelines for the Discovery Engine.
type: agent-directive
---

# Agent Directive: Python Data Pipeline Developer

## Goal
Build the **Input/Output Pipelines** for the Discovery Engine. You manage the "Feed" of strategies to test and the "Storage" of results.

## Context
The Core Engine needs a steady stream of test definitions (`strategies.json`) and a place to dump winners (`results.db`).

## Requirements

### 1. Define Input Schema (`strategies.json`)
*   Define a robust JSON schema for a "Test Job".
*   Example content:
    ```json
    [
      {
        "id": "job_001",
        "trigger": {"name": "RSI", "params": [14], "buffer": 0, "rule": ">70"},
        "confirm": {"name": "MovAvg", "params": [50], "buffer": 0, "rule": "slope_up"}
      }
    ]
    ```

### 2. Develop `StrategyLoader`
*   Script to read/validate this JSON.
*   Include a "Permutation Generator":
    *   Function that takes `RSI` and `[14, 21, 28]` and expands it into 3 separate test jobs keys.

### 3. Develop `ResultLog`
*   **Technology**: SQLite (via Python `sqlite3`).
*   **Schema**:
    *   `Table: discovery_results`
    *   `Columns`: `id`, `timestamp`, `trigger_name`, `confirm_name`, `win_rate`, `edge_score`, `trade_count`, `params_json`.
*   **Function**: `save_result(result_dict)` checking for duplicates.

### 4. Deliverables
*   `pipeline/schema.py`: Pydantic models for Input/Output.
*   `pipeline/database.py`: Sqlite wrapper.
*   `tests/test_pipeline.py`: Verify reading JSON and writing DB.

## Constraints
*   **Robustness**: Malformed JSON should not crash the pipeline; log error and skip.
*   **Separation**: Do not import `bridge` or `logic`. You are purely Data IO.
