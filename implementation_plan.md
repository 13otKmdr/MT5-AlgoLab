# 🧠 Multi-Strategy Executor Implementation Plan

## Goal
Build a robust portfolio executor capable of running 23 distinct trading strategies (unique indicator combinations per pair) simultaneously while enforcing strict risk management rules.

## Core Requirements
1.  **Dynamic Strategy Loading**: Instead of one hardcoded strategy class, we need a factory that assembles strategies based on the JSON config (e.g., specific Trigger + Confirmation indicators).
2.  **Portfolio Risk Manager**:
    -   **Currency Exposure Limit**: Max 2% risk per currency (e.g., if long EURUSD (1% risk) and short EURJPY (1% risk), no more EUR trades allowed).
    -   **Correlation Check**: (Optional for v1) Prevent correlated exposure.
3.  **Execution Engine**:
    -   Connect to MT5.
    -   Iterate through all 23 active pairs.
    -   Calculate signals using the specific indicators found by Discovery Engine.
    -   Send orders with correct position sizing based on account balance and stop loss.

## Architecture

### 1. `StrategyBuilder`
A factory class that takes a JSON config for a symbol and returns an executable strategy object.
-   Input: `{"symbol": "USDJPY", "trigger": "TRIX", "confirmation": "AROON", ...}`
-   Output: `Strategy` instance with `trix_trigger` and `aroon_confirmation` logic.

### 2. `RiskManager`
A centralized component tracking exposure.
-   Methods:
    -   `check_exposure(symbol, direction, risk_percent)` -> `bool` (Allowed/Denied)
    -   `update_exposure()`: Sync with open positions from MT5.

### 3. `PortfolioExecutor` (Main Loop)
-   Loads portfolio config.
-   Initializes 23 strategy instances.
-   In a loop (every candle close):
    -   Updates failure/connection status.
    -   For each strategy:
        -   Get Signal (Buy/Sell/Neutral).
        -   If Signal:
            -   Calculate Risk % (default 1%).
            -   Call `RiskManager.check_exposure()`.
            -   If Allowed: Execute Trade.

## Proposed Changes

### [NEW] `execution/portfolio_executor.py`
The main entry point script.
-   Loads `output/discovery_portfolio_*.json`.
-   Orchestrates the loop.

### [NEW] `StrategyFactory/strategies/dynamic_strategy.py`
A generic strategy class that composes indicators dynamically.
```python
class DynamicNNFXStrategy:
    def __init__(self, trigger_name, trigger_params, confirm_name, confirm_params):
        self.trigger = IndicatorFactory.get(trigger_name, trigger_params)
        self.confirmation = IndicatorFactory.get(confirm_name, confirm_params)
    
    def get_signal(self, data):
        # ... logic to combine trigger and confirmation ...
```

### [NEW] `StrategyFactory/risk/exposure_manager.py`
Logic for tracking currency exposure.

## Verification
-   **Dry Run**: Run the executor in "Paper Trading" mode (logging orders without sending to MT5) on the 23 pairs.
-   **Exposure Test**: Mock scenarios to verify the 2% limit blocks a 3rd trade on the same currency.

## Next Steps
1.  Create `dynamic_strategy.py` to handle the diverse indicator combos.
2.  Create `exposure_manager.py`.
3.  Create `portfolio_executor.py`.
