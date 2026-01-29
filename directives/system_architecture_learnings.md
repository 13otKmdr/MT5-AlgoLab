# System Architecture Learnings

## Import Structure Fragility
**Observed**: 2026-01-25
**Issue**: `ModuleNotFoundError: No module named 'bridge'` when importing `DiscoveryEngine.health_check`.
**Cause**: The `DiscoveryEngine` codebase uses implicit relative imports or expects to be run with the `DiscoveryEngine` directory in `sys.path`.
- `DiscoveryEngine/main.py` imports `bridge` directly (`from bridge.mt5_client...`).
- `DiscoveryEngine/__init__.py` imports `main`.
- If you import `DiscoveryEngine` as a package from the root (e.g., `import DiscoveryEngine.health_check`), it triggers `__init__`, which loads `main`, which tries to import `bridge`. If `DiscoveryEngine` is not in `sys.path`, `bridge` is not found (it's `DiscoveryEngine.bridge`).

**Resolution**:
- When running scripts from `execution/` that interact with `DiscoveryEngine` internals:
  1. Add project root to `sys.path`.
  2. **ALSO** add `DiscoveryEngine/` to `sys.path`.
  3. Import modules directly (e.g., `import health_check`, `import main`) rather than via the package (e.g., `import DiscoveryEngine.health_check`).

**Issue 2**: Module Shadowing
**Observed**: 2026-01-25
**Issue**: `AttributeError` when importing `health_check`.
**Cause**: `sys.path.append` adds paths to the end. If a standard library or pip-installed package shares the name (e.g., `health_check`), it is loaded instead of the local module.
**Resolution**:
- Use `sys.path.insert(0, path)` to prioritize local modules over site-packages.
- Or rename local modules to be unique (e.g., `discovery_health_check`).

**Issue 3**: Generic Namespace Conflicts (utils)
**Observed**: 2026-01-27
**Issue**: `ModuleNotFoundError: No module named 'utils.param_generator'` in `StrategyFactory/run_batch_backtest.py`.
**Cause**: The project has multiple `utils` directories (`DiscoveryEngine/utils` and `StrategyFactory/utils`). When both parent directories are added to `sys.path` (often manually in scripts), the Python import system gets confused and fails to locate the submodule within the intended `utils` package.
**Resolution**:
- **Avoid top-level `utils` imports** in complex multi-package projects.
- Use absolute-style imports from the package root: `from StrategyFactory.utils.param_generator import ...`.
- Ensure scripts that modify `sys.path` do so consistently and prioritize the most specific directory if generic names are used, or better yet, use absolute imports relative to the project root.

**Issue 4**: Configuration Source of Truth Discrepancy
**Observed**: 2026-01-27
**Issue**: Confusion regarding why certain indicators (e.g., ADX) appear in results even when not present in static config files (`DiscoveryEngine/config/`).
**Cause**: The `execution/run_discovery.py` script—which is the primary entry point—generates transient configs dynamically using **hardcoded indicator lists** within the script itself (e.g., `MOMENTUM_INDICATORS`, `VOLUME_INDICATORS`), completely bypassing the static JSON config files.
**Resolution**: 
- **Execution Script is Truth**: When running `run_discovery.py`, the indicators defined in that script are the ones that will be used.
- **Modify in Script**: To change the search space, you must edit the dictionary definitions in `execution/run_discovery.py`.
- **Ignore Static Configs**: When using the unified pipeline, `DiscoveryEngine/config/*.json` files are effectively ignored / superseded.

## Issue 5: Indicator Length Mismatch Causing Index Errors
**Observed**: 2026-01-28
**Issue**: `index 1092 is out of bounds for axis 0 with size 1073` during Stage 3 baseline discovery on H4 (e.g., `USDMXN.sim`).
**Cause**: Some indicator arrays were shorter than price/entry signal arrays (e.g., indicator data returned MT5-only length while price data included extended historical bars). The code indexed indicator arrays using the longer signal length, causing out-of-bounds errors.
**Resolution**: Added defensive length alignment in baseline and volume analyzers:
- Truncate `close/high/low`, trigger signals, confirmation states, baseline and volume arrays to the minimum shared length.
- Log a warning when a mismatch is detected to aid diagnosis.

## Issue 6: One Candle Rule Removed from Entry Logic
**Observed**: 2026-01-29
**Issue**: The "One Candle Rule" required the trigger indicator to have "just flipped" (changed state from the previous candle) before allowing entry. This was overly restrictive and caused missed entries when all indicators were aligned but the trigger had been signaling for multiple candles.
**Cause**: The original NNFX interpretation required detecting a fresh trigger "cross" event. However, this creates problems:
1. If C2/Volume align but trigger flipped 2+ candles ago, no entry occurs.
2. Requires lookahead logic to check if alignment happens within a "grace period".
3. Adds complexity without clear benefit—if all indicators agree, the trade direction is valid.

**Resolution**: Simplified entry logic to require only **current alignment** of all indicators:
- **Before**: Entry required trigger to flip (trig_now != trig_prev), with 1-candle grace period for C2/Volume to catch up.
- **After**: Entry valid when all indicators (Trigger, Confirmation, Volume, Baseline) are aligned at the current candle. No flip requirement.

**Files Modified**:
- `DiscoveryEngine/logic/nnfx_validation.py` - Renamed `apply_one_candle_rule` → `apply_alignment_filter` (vectorized)
- `DiscoveryEngine/logic/validation.py` - Replaced delayed entry logic with simple alignment filter
- `StrategyFactory/strategies/dynamic_strategy.py` - Simplified `get_entry_signal` to check current state only
- `production_builds/*/lib/strategy.py` - Updated all production build copies
- `skills/strategy-rules/SKILL.md` - Updated documentation

## Issue 7: ATR-Based Trailing Stop for Runner Phase
**Observed**: 2026-01-29
**Feature**: Added ATR-based trailing stop as the default exit mechanism for the runner (2nd half of trade after TP1 hit).

**Previous Behavior**: After TP1 hit (50% closed), the runner used:
- Breakeven stop loss (fixed at entry price)
- Exit indicator flip to close remaining 50%
- This often resulted in runners being stopped at breakeven or exiting prematurely on indicator noise

**New Behavior**: After TP1 hit, the system activates an ATR-based trailing stop:
1. Tracks highest high (longs) / lowest low (shorts) since TP1
2. Trails stop at `extreme_price ± (trail_mult × ATR)`
3. Only ratchets in profitable direction (never moves against trade)
4. Closes runner when price hits trailing stop

**Results**: Testing on spot_fx_tier1 H4 showed significant improvement:
- Strategies passing: 1/16 → 2/16
- NZDUSD pips: 149 → 319 (+114%)
- New strategy discovered: AUDUSD with 729 pips

**Configuration**:
- `--trail-mult N` - ATR multiplier (default: 1.0)
- `--no-trailing` - Disable trailing, use exit indicator instead

**Files Modified**:
- `StrategyFactory/backtesting/position.py` - Added trailing stop tracking fields and `update_trailing_stop()` method
- `StrategyFactory/backtesting/engine.py` - Added `trail_mult`, `use_trailing` params; trailing stop activation after TP1
- `StrategyFactory/strategies/dynamic_strategy.py` - Added `runner_mode` param to `check_exit()`; added `trailing_stop` exit reason
- `StrategyFactory/run_batch_backtest.py` - Added `--trail-mult` and `--no-trailing` CLI arguments
