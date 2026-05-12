1. **Understand the Vulnerability**:
   - The memory provided mentions: "To prevent information leakage, FastAPI HTTP 500 responses and API error payloads must return generic error messages instead of raw exception details (`str(e)`). Internal error details should be securely preserved in logs using `logger.error(..., exc_info=True)`."
   - The codebase has several places in `web/api/discovery.py`, `web/api/strategy.py`, and `web/api/results.py` where `str(e)` is being exposed in the `detail` of an `HTTPException`, which leaks internal error structures and stack trace info to the API consumer.

2. **Fix the Vulnerability**:
   - I will perform a search-and-replace to modify these error messages. I'll replace `detail=f"Failed to...: {str(e)}"` with `detail="Failed to..."` (a generic error message). The exception is already logged securely above each instance.
   - For `web/api/discovery.py`:
     - Line 225: Change `detail=str(e)` to `detail="Invalid discovery parameters provided."` (This handles `ValueError`).
     - Line 241: Change `detail=f"Failed to launch discovery: {str(e)}"` to `detail="An unexpected error occurred while launching discovery."`.
   - For `web/api/strategy.py`:
     - Line 195: Change `detail=f"Failed to get indicators: {str(e)}"` to `detail="An unexpected error occurred while retrieving indicators."`
     - Line 220: Change `detail=f"Failed to get symbols: {str(e)}"` to `detail="An unexpected error occurred while retrieving symbols."`
     - Line 308: In `run_backtest`, change `error=str(e)` to `error="An internal error occurred during backtesting."`
   - For `web/api/results.py`:
     - Line 201: Change `detail=f"Failed to query strategies: {str(e)}"` to `detail="An unexpected error occurred while querying strategies."`
     - Line 240: Change `detail=f"Failed to get summary statistics: {str(e)}"` to `detail="An unexpected error occurred while retrieving summary statistics."`
     - Line 279: Change `detail=f"Failed to get filter options: {str(e)}"` to `detail="An unexpected error occurred while retrieving filter options."`
     - Line 332: Change `detail=f"Failed to get top strategies: {str(e)}"` to `detail="An unexpected error occurred while retrieving top strategies."`
     - Line 416: Change `detail=f"Failed to export JSON: {str(e)}"` to `detail="An unexpected error occurred while exporting JSON."`
     - Line 532: Change `detail=f"Failed to export CSV: {str(e)}"` to `detail="An unexpected error occurred while exporting CSV."`
     - Line 573: Change `detail=f"Failed to get strategy: {str(e)}"` to `detail="An unexpected error occurred while retrieving the strategy."`
     - Line 622: Change `detail=f"Failed to get trades: {str(e)}"` to `detail="An unexpected error occurred while retrieving strategy trades."`
   - For `web/main.py`:
     - Line 192: Wait, `web/main.py:192` is `"message": f"Error in progress monitoring: {str(e)}"`. That's an API response, need to see if it exposes data. I'll read the code first.
     - `web/services/discovery_runner.py` line 318 `run.error_message = str(e)` is probably fine because `error_message` is logged and maybe exposed but it's not an exception directly. We need to check if it's sent to the user.

3. **Verify the Fix**:
   - Run the security tests specifically using `pytest tests/security/test_error_leakage.py`.

4. **Complete pre-commit steps**.

5. **Commit the fix**.
