## 2025-02-18 - Vectorization Wins & Type Safety
**Learning:** Replacing Python loops with Pandas rolling operations yielded ~20-50x speedups for `stochastic` and `williams_r`. However, `np.full_like` infers dtype from input; if input is int (e.g. test data), output becomes int, truncating results.
**Action:** Always specify `dtype=np.float64` when using `np.full_like` for float calculations, especially when initializing with integer inputs or prototypes.

## 2025-02-18 - STC Vectorization Success
**Learning:** Vectorizing nested Python loops in `Schaff Trend Cycle` (nested stochastic) using `pandas.rolling` yielded a ~47x speedup (0.22s to 0.005s). Complex indicators often hide massive performance gains in their helper functions.
**Action:** Always check helper functions inside indicators for nested loops that can be flattened with vectorized operations.
## 2025-02-18 - Nested Loops vs Vectorized Rolling
**Learning:** Nested loops in indicators (like Schaff Trend Cycle's `stoch_rsi`) are massive bottlenecks. Replacing an O(N*K) loop with vectorized `rolling().min()`/`max()` yielded a 62x speedup (0.23s -> 0.0037s).
**Action:** Always inspect helper functions inside indicators for hidden nested loops and replace them with Pandas rolling operations.

## 2025-02-18 - Convolution for Moving Averages
**Learning:** `np.convolve` with `mode='valid'` is a powerful replacement for sliding window dot products (like in ALMA), offering ~37x speedup over Python loops.
**Action:** When implementing weighted moving averages where weights are constant or depend on the window index, use `np.convolve`.
