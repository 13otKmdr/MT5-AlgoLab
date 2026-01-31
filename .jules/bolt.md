## 2025-02-18 - Vectorization Wins & Type Safety
**Learning:** Replacing Python loops with Pandas rolling operations yielded ~20-50x speedups for `stochastic` and `williams_r`. However, `np.full_like` infers dtype from input; if input is int (e.g. test data), output becomes int, truncating results.
**Action:** Always specify `dtype=np.float64` when using `np.full_like` for float calculations, especially when initializing with integer inputs or prototypes.

## 2025-02-18 - STC Vectorization Success
**Learning:** Vectorizing nested Python loops in `Schaff Trend Cycle` (nested stochastic) using `pandas.rolling` yielded a ~47x speedup (0.22s to 0.005s). Complex indicators often hide massive performance gains in their helper functions.
**Action:** Always check helper functions inside indicators for nested loops that can be flattened with vectorized operations.
## 2025-02-18 - Nested Loops vs Vectorized Rolling
**Learning:** Nested loops in indicators (like Schaff Trend Cycle's `stoch_rsi`) are massive bottlenecks. Replacing an O(N*K) loop with vectorized `rolling().min()`/`max()` yielded a 62x speedup (0.23s -> 0.0037s).
**Action:** Always inspect helper functions inside indicators for hidden nested loops and replace them with Pandas rolling operations.

## 2025-02-18 - Shift-Based Vectorization
**Learning:** Indicators like ROC, Momentum, and Chaikin Volatility that compare $t$ vs $t-n$ can be vectorized using `np.roll(arr, period)` and simple subtraction/division. This yields ~20-50x speedups. Critical: `np.roll` wraps around, so you MUST manually mask out the first `period` indices (`mask[:period] = False`) to prevent using wrapped data.
**Action:** Use `np.roll` with explicit masking for lookback comparisons instead of Python loops.

## 2025-02-18 - Conditional Vectorization with np.where
**Learning:** Replacing an explicit Python loop containing `if/else` logic in the `wae` (Waddah Attar Explosion) indicator with `np.where` yielded a ~5.7x speedup (0.85s -> 0.15s).
**Action:** Use `np.where(condition, true_val, false_val)` to vectorize conditional logic in indicators.

## 2025-02-18 - Convolution for Weighted Averages (ALMA)
**Learning:** `np.convolve` (with reversed weights) is a direct replacement for explicit sliding window dot-products, providing ~40x speedup for ALMA.
**Action:** Replace `for` loops doing weighted sums over windows with `np.convolve(data, weights[::-1], mode='valid')`.

## 2025-02-18 - Recursive EMA Vectorization (JMA)
**Learning:** Custom recursive moving averages (like JMA) often map directly to `pandas.ewm`. JMA was exactly an EMA with specific alpha, allowing ~20x speedup by switching to `pd.Series.ewm`.
**Action:** Check recursive loop formulas against standard EMA formulas; if they match, use `pd.ewm`.
