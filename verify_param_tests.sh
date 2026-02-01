#!/bin/bash
# Verification script for parameter generation tests
# Simulates: pytest tests/test_param_generation.py -v

echo "Running parameter generation tests..."
echo ""

python tests/run_param_tests.py
exit_code=$?

echo ""
if [ $exit_code -eq 0 ]; then
    echo "✓ All tests passed - verification successful"
else
    echo "✗ Tests failed - verification failed"
fi

exit $exit_code
