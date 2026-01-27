---
description: Run a deep, brute-force discovery scan on EURUSD using all available indicators.
---
# Deep Discovery Workflow (Any Symbol)

This workflow runs the Discovery Engine in "Comprehensive Mode" to test all available indicators on a SINGLE user-defined pair.

1.  **Define Target Symbol**
    - Decide on the asset class: **Forex** (e.g., EURUSD), **Crypto** (e.g., BTCUSD), or **Stock** (e.g., AAPL).
    - If no symbol is active, **Stop and specificy the target**.
    - Update `DiscoveryEngine/config/nnfx_strategies.json`:
        - Set `"symbols": ["YOUR_CHOSEN_SYMBOL"]`

2.  **Update Configuration**
    - Edit `DiscoveryEngine/config/nnfx_strategies.json`
    - Set `timeframe` to a list (e.g., `["M5", "M15", "H1", "H4", "D1"]`) or a single string.
    - Ensure `indicators` list includes `ALL` available types (Volume, Trend, Momentum)
    - **Tip**: The engine will now iterate through ALL defined timeframes for the chosen symbol.

2.  **Run Discovery Engine**
    ```bash
    python DiscoveryEngine/main_nnfx.py --deep-scan
    ```
    *(Note: `--deep-scan` assumes the script supports iteration of all library items. If not, use standard run with expanded config)*

3.  **Review Results**
    - Check `Validation Report` for top performers.
    - Look for `Win Rate > 60%` and `Sharpe > 0.2`.

4.  **Save Candidates**
    - Copy promising configs to `StrategyFactory/candidates/` for optimization.

5. Report Results:
    // turbo
    ```powershell
    python execution/report_discovery_metrics.py --file DiscoveryEngine/database/nnfx_candidates.json
    ```

