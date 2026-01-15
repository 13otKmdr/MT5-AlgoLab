"""
Test Runner for Discovery Engine
"""
import pytest
import sys
import os
from pathlib import Path

def main():
    # Ensure current directory is in path
    project_root = Path(__file__).parent
    sys.path.insert(0, str(project_root))
    
    # Run pytest on logic directory
    print(f"Running tests in {project_root / 'logic'}...")
    retcode = pytest.main([
        str(project_root / "logic"),
        "-v",
        "--tb=short"
    ])
    
    sys.exit(retcode)

if __name__ == "__main__":
    main()
