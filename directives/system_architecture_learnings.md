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

