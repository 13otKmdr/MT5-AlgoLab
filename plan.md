1. **Optimize Chandelier Exit Indicator**:
   - In `DiscoveryEngine/indicators/baseline/chandelier_exit.py`, vectorization can replace the `for i in range(n)` loop for calculating `highest_high` and `lowest_low`.
   - Update `long_exit` and `short_exit` basic calculations using `pandas.Series.rolling(window).max()` and `min()`.
   - Note: The trend updates and path-dependent band modification will still require a loop, but the bottleneck (nested min/max calculation over a lookback window) will be fully vectorized.
2. **Complete Pre-Commit Steps**:
   - Run tests and pre-commit steps to ensure proper testing, verification, review, and reflection are done.
3. **Submit the PR**:
   - Create a commit and a PR with detailed performance impact.
