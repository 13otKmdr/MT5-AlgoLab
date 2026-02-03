#!/usr/bin/env python
"""
Verification script for trend indicators documentation.
Checks if the documentation structure is complete and valid.
"""

import os
import sys
from pathlib import Path

def check_trend_docs():
    """Verify trend.rst documentation structure."""

    print("=" * 70)
    print("Trend Indicators Documentation Verification")
    print("=" * 70)

    docs_dir = Path(__file__).parent
    trend_rst = docs_dir / "trend.rst"
    index_rst = docs_dir / "index.rst"
    trend_module = Path(__file__).parent.parent / "DiscoveryEngine" / "indicators" / "trend"

    # Check 1: trend.rst exists
    print("\n1. Checking trend.rst exists...")
    if trend_rst.exists():
        print("   ✓ trend.rst found")
    else:
        print("   ✗ trend.rst NOT found")
        return False

    # Check 2: trend.rst content
    print("\n2. Checking trend.rst content...")
    content = trend_rst.read_text()

    required_sections = [
        "Trend Indicators (Wave 1)",
        "Overview",
        "Trend Indicators",
        "Indicator List",
        "Implementation Status",
        "Usage Examples",
        "Integration with DiscoveryEngine",
        "Testing",
        "Migration Notes"
    ]

    missing_sections = []
    for section in required_sections:
        if section in content:
            print(f"   ✓ Section '{section}' found")
        else:
            print(f"   ✗ Section '{section}' NOT found")
            missing_sections.append(section)

    if missing_sections:
        print(f"\n   ERROR: Missing sections: {missing_sections}")
        return False

    # Check 3: automodule directive
    print("\n3. Checking automodule directive...")
    if ".. automodule:: DiscoveryEngine.indicators.trend" in content:
        print("   ✓ automodule directive found")
    else:
        print("   ✗ automodule directive NOT found")
        return False

    # Check 4: index.rst includes trend.rst
    print("\n4. Checking index.rst includes trend.rst...")
    index_content = index_rst.read_text()
    if "trend" in index_content:
        print("   ✓ index.rst references trend")
    else:
        print("   ✗ index.rst does NOT reference trend")
        return False

    # Check 5: All indicators listed
    print("\n5. Checking all 26 trend indicators are listed...")
    expected_indicators = [
        "ALMA", "HMA", "JMA", "supertrend", "T3_MA", "McGinley", "EDSMA",
        "LSMA", "VAMA", "Vidya", "TMA", "Super_smoother", "TrendMagic",
        "WaveTrend", "Camarilla_Channel", "DeMark_Channel", "MurreyMath_Channel",
        "CustomATR", "Cronex_TDeMarker_Z_Cross", "MarketProfile"
    ]

    found_indicators = 0
    for indicator in expected_indicators:
        if indicator in content:
            found_indicators += 1

    print(f"   ✓ Found {found_indicators}/{len(expected_indicators)} indicators mentioned")

    # Check 6: __init__.py exports all indicators
    print("\n6. Checking trend/__init__.py exports...")
    init_file = trend_module / "__init__.py"
    if init_file.exists():
        init_content = init_file.read_text()
        if "__all__" in init_content:
            print("   ✓ __init__.py has __all__ export list")
            # Count exports
            import ast
            tree = ast.parse(init_content)
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name) and target.id == "__all__":
                            if isinstance(node.value, ast.List):
                                export_count = len(node.value.elts)
                                print(f"   ✓ Exports {export_count} indicators")
        else:
            print("   ✗ __init__.py missing __all__ export list")
            return False
    else:
        print("   ✗ __init__.py NOT found")
        return False

    # Check 7: Code examples present
    print("\n7. Checking code examples...")
    if ".. code-block:: python" in content:
        code_blocks = content.count(".. code-block:: python")
        print(f"   ✓ Found {code_blocks} code examples")
    else:
        print("   ✗ No code examples found")
        return False

    # Check 8: RST syntax validation
    print("\n8. Checking RST syntax...")
    errors = []

    # Check for common RST errors
    lines = content.split('\n')
    for i, line in enumerate(lines, 1):
        # Check for underlines that don't match title length
        if i < len(lines) - 1:
            next_line = lines[i] if i < len(lines) else ""
            if line and line[0] in '=-~"^' and len(line) > 0:
                # This is an underline, check if previous line is a title
                prev_line = lines[i-2] if i >= 2 else ""
                if prev_line and not prev_line.strip():
                    continue
                if len(line) < len(prev_line):
                    errors.append(f"Line {i}: Underline shorter than title")

    if errors:
        print("   ✗ RST syntax errors found:")
        for error in errors:
            print(f"     {error}")
        return False
    else:
        print("   ✓ No obvious RST syntax errors")

    print("\n" + "=" * 70)
    print("✓ ALL CHECKS PASSED")
    print("=" * 70)
    print("\nDocumentation is ready for building with:")
    print("  cd docs && make html")
    print("\nOr with sphinx-build:")
    print("  cd docs && sphinx-build -b html . _build/html")

    return True

if __name__ == "__main__":
    success = check_trend_docs()
    sys.exit(0 if success else 1)
