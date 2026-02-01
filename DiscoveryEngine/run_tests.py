"""
Test Runner for Discovery Engine
"""
import pytest
import sys
import os
from pathlib import Path
from unittest.mock import MagicMock

def main():
    # Mock MetaTrader5 if not present (for CI/Headless environments)
    if 'MetaTrader5' not in sys.modules:
        sys.modules['MetaTrader5'] = MagicMock()

    # Ensure current directory is in path
    project_root = Path(__file__).parent
    sys.path.insert(0, str(project_root))
    
    # Run pytest on logic directory
    # Override coverage fail under because we are only running a subset of tests.
    # We restrict coverage scope to the logic directory to make the report somewhat meaningful.
    print(f"Running tests in {project_root / 'logic'}...")
    retcode = pytest.main([
        str(project_root / "logic"),
        "-v",
        "--tb=short",
        f"--cov={str(project_root / 'logic')}",
        "--cov-fail-under=0"
    ])
    
    sys.exit(retcode)

if __name__ == "__main__":
    main()
