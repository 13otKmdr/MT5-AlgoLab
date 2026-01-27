---
name: system-validation
description: Deterministic verification sequence for Discovery Engine system integrity
---

# System Validation Skill

**Version:** 1.0
**Status:** ACTIVE

Use this skill to verify the integrity of the Discovery Engine system (MT5 <> Python Bridge) before running discovery campaigns.

## 1. Objective
Provide a deterministic verification sequence that ensures the Discovery Engine is operational.

## 2. Verification Layers

### Layer 1: Connectivity (The Link)
**Goal:** Verify Python can talk to MT5 and MT5 is responding.
- **Tool:** `DiscoveryEngine/health_check.py --mode connectivity`
- **Success Criteria:**
    - `MT5 TERMINAL: CONNECTED`

### Layer 2: Logic (The Brain)
**Goal:** Ensure the NNFX signal detection and math are correct.
- **Tool:** `pytest DiscoveryEngine/logic/`
- **Success Criteria:**
    - `validation.py` tests: 100% PASS
    - `statistics.py` tests: 100% PASS (Verify Edge Score vs expected)

### Layer 3: Execution (The Pipeline)
**Goal:** Verify a full test cycle can run and save results.
- **Tool:** `DiscoveryEngine/main.py --test-run`
- **Success Criteria:**
    - Single strategy combination finishes without error.
    - Result exists in `database/results.sqlite`.
    - `database/candidates.json` is updated.

## 3. Quick Commands

```bash
# Full system health check
python DiscoveryEngine/health_check.py --mode all

# Run logic unit tests
python DiscoveryEngine/run_tests.py
```

## 4. Required Tools
- `pip install MetaTrader5 numpy pandas pytest`
- MT5 terminal with Allowed DLLs enabled
