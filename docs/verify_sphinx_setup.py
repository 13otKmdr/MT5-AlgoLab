#!/usr/bin/env python
"""
Verification script for Sphinx documentation framework.
Validates that all required files exist and configuration is correct.
"""

import os
import sys
from pathlib import Path

def verify_sphinx_setup():
    """Verify Sphinx documentation framework is properly set up."""

    print("=" * 70)
    print("Sphinx Documentation Framework Verification")
    print("=" * 70)
    print()

    # Check required files
    required_files = [
        'conf.py',
        'index.rst',
        'indicators.rst',
        'Makefile',
        'make.bat'
    ]

    print("1. Checking required files...")
    all_files_exist = True
    for file in required_files:
        path = Path(file)
        if path.exists():
            size = path.stat().st_size
            print(f"   ✓ {file} ({size} bytes)")
        else:
            print(f"   ✗ {file} - MISSING")
            all_files_exist = False

    if not all_files_exist:
        print("\n❌ FAILED: Some required files are missing")
        return False

    print(f"\n✓ All {len(required_files)} required files present\n")

    # Check directories
    print("2. Checking required directories...")
    required_dirs = ['_static', '_templates']
    all_dirs_exist = True
    for dir_name in required_dirs:
        path = Path(dir_name)
        if path.exists() and path.is_dir():
            print(f"   ✓ {dir_name}/")
        else:
            print(f"   ✗ {dir_name}/ - MISSING")
            all_dirs_exist = False

    if not all_dirs_exist:
        print("\n❌ FAILED: Some required directories are missing")
        return False

    print(f"\n✓ All {len(required_dirs)} required directories present\n")

    # Validate conf.py
    print("3. Validating conf.py...")
    try:
        with open('conf.py', 'r') as f:
            conf_content = f.read()

        # Check for required configuration
        required_configs = [
            ('project', 'project name'),
            ('copyright', 'copyright'),
            ('author', 'author'),
            ('extensions', 'extensions list'),
            ('html_theme', 'HTML theme'),
            ('master_doc', 'master document')
        ]

        all_configs_present = True
        for config_name, description in required_configs:
            if config_name in conf_content:
                print(f"   ✓ {config_name} ({description})")
            else:
                print(f"   ✗ {config_name} - MISSING")
                all_configs_present = False

        if not all_configs_present:
            print("\n❌ FAILED: Some required configuration is missing")
            return False

        # Check for required extensions
        required_extensions = [
            'sphinx.ext.autodoc',
            'sphinx.ext.napoleon',
            'sphinx.ext.viewcode',
        ]

        all_extensions_present = True
        for ext in required_extensions:
            if ext in conf_content:
                print(f"   ✓ {ext}")
            else:
                print(f"   ✗ {ext} - MISSING")
                all_extensions_present = False

        if not all_extensions_present:
            print("\n❌ FAILED: Some required extensions are missing")
            return False

        print("\n✓ conf.py configuration is valid\n")

    except Exception as e:
        print(f"\n❌ FAILED: Error reading conf.py: {e}")
        return False

    # Validate index.rst
    print("4. Validating index.rst...")
    try:
        with open('index.rst', 'r') as f:
            index_content = f.read()

        # Check for required sections
        required_sections = [
            ('.. toctree::', 'table of contents directive'),
            ('indicators', 'indicators reference'),
            ('Overview', 'overview section'),
        ]

        all_sections_present = True
        for section, description in required_sections:
            if section in index_content:
                print(f"   ✓ {section} ({description})")
            else:
                print(f"   ✗ {section} - MISSING")
                all_sections_present = False

        if not all_sections_present:
            print("\n❌ FAILED: Some required sections are missing")
            return False

        print("\n✓ index.rst structure is valid\n")

    except Exception as e:
        print(f"\n❌ FAILED: Error reading index.rst: {e}")
        return False

    # Validate indicators.rst
    print("5. Validating indicators.rst...")
    try:
        with open('indicators.rst', 'r') as f:
            indicators_content = f.read()

        # Check for required sections
        required_sections = [
            ('.. automodule::', 'autodoc directives'),
            ('Baseline Indicators', 'baseline indicators section'),
            ('Trigger Indicators', 'trigger indicators section'),
            ('BaseIndicator', 'BaseIndicator class'),
            ('IndicatorRegistry', 'IndicatorRegistry class'),
            ('Usage Examples', 'usage examples'),
        ]

        all_sections_present = True
        for section, description in required_sections:
            if section in indicators_content:
                print(f"   ✓ {section} ({description})")
            else:
                print(f"   ✗ {section} - MISSING")
                all_sections_present = False

        if not all_sections_present:
            print("\n❌ FAILED: Some required sections are missing")
            return False

        print("\n✓ indicators.rst structure is valid\n")

    except Exception as e:
        print(f"\n❌ FAILED: Error reading indicators.rst: {e}")
        return False

    # Check Makefile
    print("6. Validating Makefile...")
    try:
        with open('Makefile', 'r') as f:
            makefile_content = f.read()

        # Check for key Makefile components (not 'html' which is a dynamic target)
        if 'SPHINXBUILD' in makefile_content and '$@' in makefile_content and 'BUILDDIR' in makefile_content:
            print("   ✓ Makefile structure valid (SPHINXBUILD, target pattern, BUILDDIR)")
            print("\n✓ Makefile is valid\n")
        else:
            print("\n❌ FAILED: Makefile structure invalid\n")
            return False

    except Exception as e:
        print(f"\n❌ FAILED: Error reading Makefile: {e}")
        return False

    # Summary
    print("=" * 70)
    print("✅ SPHINX DOCUMENTATION FRAMEWORK SETUP COMPLETE")
    print("=" * 70)
    print()
    print("Summary:")
    print(f"  - All {len(required_files)} required files present")
    print(f"  - All {len(required_dirs)} required directories present")
    print("  - conf.py configuration valid")
    print("  - index.rst structure valid")
    print("  - indicators.rst structure valid")
    print("  - Makefile valid")
    print()
    print("Next steps:")
    print("  1. Install Sphinx: pip install sphinx sphinx-rtd-theme sphinx-autodoc-typehints")
    print("  2. Build documentation: cd docs && make html")
    print("  3. View documentation: open _build/html/index.html")
    print()

    return True

if __name__ == '__main__':
    # Change to docs directory
    docs_dir = Path(__file__).parent
    os.chdir(docs_dir)

    success = verify_sphinx_setup()
    sys.exit(0 if success else 1)
