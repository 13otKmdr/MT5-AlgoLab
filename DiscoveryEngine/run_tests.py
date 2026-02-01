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
    
    # Run pytest on logic directory and security tests
    print(f"Running tests in {project_root / 'logic'} and security tests...")
    retcode = pytest.main([
        str(project_root / "logic"),
        str(project_root.parent / "tests" / "security"),
        "-v",
        "--tb=short"
    ])
    
    sys.exit(retcode)

if __name__ == "__main__":
    main()
