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

## 2025-02-18 - WMA Vectorization with np.convolve
**Learning:** Replacing an explicit Python loop for Weighted Moving Average (WMA) with `np.convolve(prices, weights[::-1], mode='valid')` yielded a ~97x speedup (0.075s -> 0.00078s for 10k points).
**Action:** Use `np.convolve` with reversed weights for any linear weighted sum or moving average calculation instead of manual loops.

## 2025-02-18 - Vectorizing Recursive Loops with EWM
**Learning:** Recursive Python loops of the form `y[i] = alpha*x[i] + (1-alpha)*y[i-1]` (common in filters like Fisher Transform) can be vectorized using `pd.Series(x).ewm(alpha=alpha, adjust=False).mean()`. This also fixes bugs where `NaN`s propagate indefinitely if not handled correctly.
**Action:** Use `ewm(alpha=..., adjust=False)` to vectorize first-order recursive filters, ensuring `NaN`s in input are handled (e.g. filled with 0) before applying `ewm`.

## 2025-02-18 - EhlersCG and CMO Vectorization
**Learning:** `EhlersCG` was computing an iterative sum that can be fully vectorized using `np.convolve(prices, weights, mode='valid')`. `CMO` had an iterative loop just to do an array division while preventing zero division, which can be done natively with `numpy` masks. These optimizations give up to 10-100x speedups.
**Action:** Replace iterative backward-looking weighted sums with `np.convolve` and manual iterative element-wise division loops with vectorized array masks in NumPy.

## 2025-02-18 - Aroon Vectorization
**Learning:** `Aroon` indicator's iterative array slicing for `.argmax()` and `.argmin()` can be vectorized using `numpy.lib.stride_tricks.sliding_window_view` combined with `.argmax(axis=1)`. This results in >20x speedup for calculating rolling window max/min indices.
**Action:** Replace explicit Python loops using window slicing with `numpy.lib.stride_tricks.sliding_window_view` for rolling array indices lookups.
