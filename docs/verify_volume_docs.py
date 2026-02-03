#!/usr/bin/env python
"""Verify volume.rst documentation structure and formatting."""

import re
from pathlib import Path


def verify_rst_underlines(filepath):
    """Verify RST heading underlines match heading text length."""
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    errors = []
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        # Check if next line is an underline
        if i + 1 < len(lines):
            next_line = lines[i + 1].rstrip()
            if next_line and all(c in '=-~^"#$%&*()+/<>|' for c in next_line):
                # This is a heading with underline
                expected_len = len(line)
                actual_len = len(next_line)
                if expected_len != actual_len:
                    errors.append(
                        f"Line {i+2}: Underline length mismatch: "
                        f"'{line}' (len={expected_len}) "
                        f"but underline has {actual_len} chars"
                    )
        i += 1

    return errors


def verify_structure(filepath):
    """Verify required sections exist in volume.rst."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    required_sections = [
        "Volume Indicators (Wave 4)",
        "Overview",
        "Wave 4 Migration Results",
        "Volume Indicators",
        "Indicator List",
        "Implementation Status",
        "Usage Examples",
        "Integration with DiscoveryEngine",
        "Testing",
        "Migration Notes",
    ]

    missing_sections = []
    for section in required_sections:
        if section not in content:
            missing_sections.append(section)

    return missing_sections


def verify_directives(filepath):
    """Verify Sphinx directives are present."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    required_directives = [
        ".. automodule:: DiscoveryEngine.indicators.volume",
        ".. code-block::",
        ".. toctree::",
    ]

    missing_directives = []
    for directive in required_directives:
        if directive not in content:
            missing_directives.append(directive)

    return missing_directives


def verify_indicator_list(filepath):
    """Verify all 21 indicators are documented."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    expected_indicators = [
        "OBV",
        "MFI",
        "Normalized Volume",
        "Chaikin Money Flow",
        "CMF",
        "Klinger Oscillator",
        "TDFI",
        "Volatility Ratio",
        "Historical Volatility",
        "Chaikin Volatility",
        "Ulcer Index",
        "Bollinger Width",
        "Keltner Width",
        "Donchian Width",
        "Mass Index",
        "Silence",
        "Stiffness",
        "TTMS",
        "WAE",
        "William Vix Fix",
        "Volume Oscillator",
    ]

    missing_indicators = []
    for indicator in expected_indicators:
        if indicator not in content:
            missing_indicators.append(indicator)

    return missing_indicators


def verify_index_integration():
    """Verify volume.rst is included in index.rst toctree."""
    index_path = Path("docs/index.rst")
    with open(index_path, 'r', encoding='utf-8') as f:
        content = f.read()

    if "volume" not in content:
        return ["volume.rst not included in index.rst toctree"]
    return []


def main():
    """Run all verification checks."""
    print("=" * 70)
    print("Verifying volume.rst documentation")
    print("=" * 70)

    volume_rst = Path("docs/volume.rst")

    # Check file exists
    if not volume_rst.exists():
        print("❌ FAIL: volume.rst does not exist")
        return 1

    print(f"✓ File exists: {volume_rst}")
    print(f"✓ File size: {volume_rst.stat().st_size} bytes")

    # Verify RST underlines
    print("\n1. Checking RST underline lengths...")
    underline_errors = verify_rst_underlines(volume_rst)
    if underline_errors:
        print("❌ FAIL: RST underline errors found:")
        for error in underline_errors:
            print(f"   {error}")
    else:
        print("✓ PASS: All RST underlines match heading lengths")

    # Verify structure
    print("\n2. Checking required sections...")
    missing_sections = verify_structure(volume_rst)
    if missing_sections:
        print("❌ FAIL: Missing required sections:")
        for section in missing_sections:
            print(f"   - {section}")
    else:
        print("✓ PASS: All required sections present")

    # Verify directives
    print("\n3. Checking Sphinx directives...")
    missing_directives = verify_directives(volume_rst)
    if missing_directives:
        print("❌ FAIL: Missing required directives:")
        for directive in missing_directives:
            print(f"   - {directive}")
    else:
        print("✓ PASS: All required directives present")

    # Verify indicator list
    print("\n4. Checking indicator documentation...")
    missing_indicators = verify_indicator_list(volume_rst)
    if missing_indicators:
        print("❌ FAIL: Missing indicator documentation:")
        for indicator in missing_indicators:
            print(f"   - {indicator}")
    else:
        print(f"✓ PASS: All 21 indicators documented")

    # Verify index integration
    print("\n5. Checking index.rst integration...")
    index_errors = verify_index_integration()
    if index_errors:
        print("❌ FAIL: Integration errors:")
        for error in index_errors:
            print(f"   {error}")
    else:
        print("✓ PASS: volume.rst included in index.rst toctree")

    # Summary
    all_errors = (
        underline_errors + missing_sections + missing_directives + missing_indicators + index_errors
    )

    print("\n" + "=" * 70)
    if all_errors:
        print(f"❌ VERIFICATION FAILED: {len(all_errors)} error(s) found")
        return 1
    else:
        print("✓ ALL VERIFICATION CHECKS PASSED")
        print("\nDocumentation is ready for Sphinx build:")
        print("  cd docs && make html")
        return 0


if __name__ == "__main__":
    exit(main())
