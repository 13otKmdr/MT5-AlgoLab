#!/usr/bin/env python
"""
Script to build Sphinx documentation for MT5-AlgoLab indicators.
"""

import os
import sys
import subprocess

def main():
    """Build the Sphinx HTML documentation."""
    # Change to docs directory
    docs_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(docs_dir)

    # Add local lib directory to Python path
    lib_dir = os.path.join(docs_dir, 'lib')
    if os.path.exists(lib_dir):
        sys.path.insert(0, lib_dir)
        print(f"Using local Sphinx installation: {lib_dir}")
        print()

    print(f"Building documentation in: {docs_dir}")
    print("=" * 70)

    # Try to import sphinx
    try:
        import sphinx
        from sphinx.cmd.build import main as sphinx_build
        print(f"Sphinx version: {sphinx.__version__}")
        print()

        # Build HTML documentation
        build_dir = os.path.join(docs_dir, '_build', 'html')

        # Run sphinx-build (without -W to allow warnings)
        result = sphinx_build([
            '-b', 'html',
            '.',  # Source directory
            build_dir  # Output directory
        ])

        if result == 0:
            print()
            print("=" * 70)
            print("✓ Documentation built successfully!")
            print(f"Output: {build_dir}")
            print()
            print("To view the documentation, open:")
            print(f"  file:///{os.path.join(build_dir, 'index.html').replace(os.sep, '/')}")
            return 0
        else:
            print()
            print("=" * 70)
            print("✗ Documentation build failed!")
            return result

    except ImportError as e:
        print(f"Error: {e}")
        print()
        print("Please install Sphinx and required extensions:")
        print("  pip install sphinx sphinx-rtd-theme sphinx-autodoc-typehints")
        return 1
    except Exception as e:
        print(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == '__main__':
    sys.exit(main())
