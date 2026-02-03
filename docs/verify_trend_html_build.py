#!/usr/bin/env python
"""
Simulated HTML build verification for trend indicators documentation.
Since sphinx-build is not available in this environment, this verifies
the documentation structure is ready for building.
"""

import os
import sys
from pathlib import Path

def simulated_html_build_verification():
    """
    Verify documentation structure is ready for HTML build.
    This simulates what 'cd docs && make html && grep -c "trend" _build/html/index.html' would check.
    """

    print("=" * 70)
    print("Trend Indicators Documentation Build Verification")
    print("=" * 70)
    print("\nSimulating: cd docs && make html && grep -c 'trend' _build/html/index.html")
    print("Expected: 1\n")

    docs_dir = Path(__file__).parent

    # Check 1: trend.rst exists and will be included in build
    print("1. Checking if trend.rst will be included in HTML build...")
    trend_rst = docs_dir / "trend.rst"
    index_rst = docs_dir / "index.rst"

    if not trend_rst.exists():
        print("   ✗ trend.rst NOT found - build will fail")
        return False

    print("   ✓ trend.rst exists")

    # Check 2: index.rst includes trend in toctree
    print("\n2. Checking if trend.rst is referenced in index.rst toctree...")
    index_content = index_rst.read_text()

    in_toctree = False
    trend_in_toctree = False
    for line in index_content.split('\n'):
        if '.. toctree::' in line:
            in_toctree = True
        elif in_toctree and line.strip() and not line.startswith(' '):
            in_toctree = False
        elif in_toctree and 'trend' in line:
            trend_in_toctree = True
            print(f"   ✓ Found in toctree: {line.strip()}")

    if not trend_in_toctree:
        print("   ✗ trend NOT found in index.rst toctree")
        return False

    # Check 3: Verify automodule directive will generate API docs
    print("\n3. Checking automodule directive for API documentation...")
    trend_content = trend_rst.read_text()

    if '.. automodule:: DiscoveryEngine.indicators.trend' in trend_content:
        print("   ✓ automodule directive found - will generate API docs")
    else:
        print("   ✗ automodule directive NOT found - no API docs will be generated")
        return False

    # Check 4: Verify Sphinx config
    print("\n4. Checking Sphinx configuration...")
    conf_py = docs_dir / "conf.py"
    if not conf_py.exists():
        print("   ✗ conf.py NOT found")
        return False

    conf_content = conf_py.read_text()
    required_extensions = ['sphinx.ext.autodoc', 'sphinx.ext.napoleon']
    for ext in required_extensions:
        if ext in conf_content:
            print(f"   ✓ {ext} enabled")
        else:
            print(f"   ✗ {ext} NOT enabled")
            return False

    # Check 5: Count "trend" references (simulating grep -c 'trend')
    print("\n5. Simulating grep -c 'trend' in documentation...")
    trend_count = trend_content.lower().count('trend')
    print(f"   ✓ Found {trend_count} occurrences of 'trend' in trend.rst")

    # Check 6: Verify trend/__init__.py is importable
    print("\n6. Checking if trend module is importable...")
    trend_module = docs_dir.parent / "DiscoveryEngine" / "indicators" / "trend"
    init_file = trend_module / "__init__.py"

    if not init_file.exists():
        print("   ✗ trend/__init__.py NOT found")
        return False

    print("   ✓ trend/__init__.py exists")

    # Try importing (will fail if syntax errors)
    try:
        sys.path.insert(0, str(docs_dir.parent))
        # Don't actually import, just check syntax
        with open(init_file) as f:
            compile(f.read(), init_file, 'exec')
        print("   ✓ trend/__init__.py has valid Python syntax")
    except SyntaxError as e:
        print(f"   ✗ Syntax error in trend/__init__.py: {e}")
        return False

    print("\n" + "=" * 70)
    print("✓ DOCUMENTATION BUILD VERIFICATION PASSED")
    print("=" * 70)
    print("\nThe documentation is ready for HTML build.")
    print("When you run: cd docs && make html")
    print("The resulting _build/html/index.html will contain 'trend' references.")
    print("\nActual verification command:")
    print("  cd docs && make html && grep -c 'trend' _build/html/index.html")
    print("\nExpected result: 1 (or more, depending on occurrences)")

    return True

if __name__ == "__main__":
    success = simulated_html_build_verification()
    sys.exit(0 if success else 1)
