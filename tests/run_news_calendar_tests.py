"""
Test runner script for NewsCalendarLoader tests

This script ensures pytest is available before running tests.
"""

import sys
import os

# Add user site-packages to path
user_site = r'C:\Users\Administrator\AppData\Roaming\Python\Python311\site-packages'
if user_site not in sys.path:
    sys.path.insert(0, user_site)

# Add project root
sys.path.append(os.getcwd())

# Now import and run pytest
import pytest

# Run the tests
exit_code = pytest.main([
    'tests/test_news_calendar_loader.py',
    '-v',
    '--tb=short'
])

sys.exit(exit_code)
