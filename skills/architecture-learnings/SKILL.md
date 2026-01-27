---
name: architecture-learnings
description: System architecture learnings and common pitfalls to avoid
---

# Architecture Learnings Skill

Reference this skill when encountering system errors or planning architectural changes. Contains documented learnings from past issues.

## Import Structure Fragility

**Issue**: `ModuleNotFoundError: No module named 'bridge'` when importing `DiscoveryEngine.health_check`

**Cause**: The `DiscoveryEngine` codebase uses implicit relative imports or expects to be run with the `DiscoveryEngine` directory in `sys.path`.
- `DiscoveryEngine/main.py` imports `bridge` directly (`from bridge.mt5_client...`)
- `DiscoveryEngine/__init__.py` imports `main`
- If you import `DiscoveryEngine` as a package from the root, it triggers `__init__`, which loads `main`, which tries to import `bridge`

**Resolution**:
When running scripts from `execution/` that interact with `DiscoveryEngine` internals:
1. Add project root to `sys.path`
2. **ALSO** add `DiscoveryEngine/` to `sys.path`
3. Import modules directly (e.g., `import health_check`) rather than via the package

## Module Shadowing

**Issue**: `AttributeError` when importing `health_check`

**Cause**: `sys.path.append` adds paths to the end. If a standard library or pip-installed package shares the name, it is loaded instead of the local module.

**Resolution**:
- Use `sys.path.insert(0, path)` to prioritize local modules over site-packages
- Or rename local modules to be unique (e.g., `discovery_health_check`)

## Key Patterns

### Correct Import Pattern
```python
import sys
from pathlib import Path

# Add paths at the FRONT to prioritize local modules
root = Path(__file__).parent.parent
sys.path.insert(0, str(root))
sys.path.insert(0, str(root / "DiscoveryEngine"))

# Now import directly
import health_check
import main
```

### Incorrect Import Pattern
```python
# This can fail due to implicit relative imports
from DiscoveryEngine import health_check
```
