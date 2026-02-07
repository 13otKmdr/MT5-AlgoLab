## 2024-05-24 - Vectorizing Recursive Filters with Pandas EWM
**Learning:** Recursive IIR filters (like Laguerre) often look like `y[i] = a*x[i] + b*y[i-1]`. These can be vectorized using `pd.Series.ewm(alpha=1-b, adjust=False)` by transforming the input `x` to `x / (1-b)` and handling initialization carefully. This pattern yielded ~3x speedup for Laguerre.
**Action:** Look for other recursive indicators (TRIX, SuperTrend?) that fit this pattern and apply `ewm` vectorization instead of loops.

## 2024-05-24 - Test Data Sufficiency
**Learning:** Indicators with long warmup periods (like PMO with double smoothing) may fail tests if the test dataset is too small (e.g., 50 points), returning all NaNs.
**Action:** Ensure test datasets are sufficiently large (e.g., >100 points) for indicators with complex smoothing or lag.
