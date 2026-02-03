# MT5-AlgoLab Documentation

This directory contains the complete Sphinx documentation for MT5-AlgoLab, including comprehensive API reference for all ported indicators.

## Build Instructions

### Option 1: Using the build script (Recommended)

```bash
cd docs
python build_docs.py
```

This will:
- Automatically install Sphinx locally if needed
- Build HTML documentation in `_build/html/`
- Display any warnings or errors

### Option 2: Using Sphinx directly

If you have Sphinx installed system-wide:

```bash
cd docs
sphinx-build -b html . _build/html
```

Or using make (if available):

```bash
cd docs
make html
```

## Installation

If you need to install Sphinx dependencies:

```bash
pip install sphinx sphinx-rtd-theme sphinx-autodoc-typehints
```

Or install locally in the docs directory (no system permissions required):

```bash
cd docs
pip install --target ./lib sphinx sphinx-rtd-theme sphinx-autodoc-typehints
```

## View Documentation

After building, open the documentation in your browser:

```bash
# On Windows
start _build/html/index.html

# On macOS
open _build/html/index.html

# On Linux
xdg-open _build/html/index.html
```

Or navigate to:
```
file:///path/to/docs/_build/html/index.html
```

## Documentation Structure

- **index.rst** - Main documentation index
- **indicators.rst** - Complete API reference for all indicators
- **trend.rst** - Trend indicators documentation (26 indicators, Wave 1)
- **momentum.rst** - Momentum indicators documentation (16 indicators, Wave 2)
- **volatility.rst** - Volatility indicators documentation (5 indicators, Wave 3)
- **volume.rst** - Volume indicators documentation (21 indicators, Wave 4)

## Coverage

This documentation covers:

- **123 total indicators** across 7 categories:
  - Trend: 26 indicators
  - Momentum: 16 indicators
  - Volatility: 5 indicators
  - Volume: 21 indicators
  - Baseline: 21 indicators
  - Trigger: 24 indicators
  - Pilot: 10 indicators

- **Complete API reference** with:
  - Auto-generated from docstrings
  - Parameter descriptions
  - Return types
  - Usage examples
  - Integration guides

- **Architecture documentation**:
  - DiscoveryEngine integration patterns
  - Indicator development guide
  - Testing strategies
  - Migration notes

## Maintenance

When adding new indicators:

1. Ensure docstrings follow NumPy style guide
2. Add category-specific documentation (e.g., trend.rst for trend indicators)
3. Rebuild documentation: `python build_docs.py`
4. Verify HTML output contains new indicators

## Troubleshooting

### Import errors during build

Warnings about missing modules (numpy, pandas, MetaTrader5) are normal during documentation build. These are runtime dependencies, not build dependencies. The documentation will still build correctly.

### Build failures

If the build fails:

1. Check that all RST files have valid syntax
2. Verify `conf.py` configuration is correct
3. Ensure all referenced documents exist
4. Check for circular references

### Missing API documentation

If automodule directives fail:

1. Verify indicator modules can be imported
2. Check `sys.path` in `conf.py` includes project root
3. Ensure all dependencies are installed for testing

## Verification

To verify the documentation built correctly:

```bash
cd docs
grep -c 'API Reference' _build/html/index.html
```

Expected: ≥1 (should find at least one occurrence)
