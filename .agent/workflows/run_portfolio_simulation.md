---
description: Simulate a portfolio of strategies across 28 pairs with currency exposure limits.
---
# Portfolio Simulation Workflow (28 Major Pairs)

This workflow simulates trading the 28 Major Pairs simultaneously (derived from the 8 major currencies: USD, EUR, JPY, GBP, AUD, CAD, CHF, NZD), ensuring that total risk exposure to any single currency never exceeds 2%.

1.  **Prerequisites**
    - Ensure you have valid strategies for the 28 target pairs:
      - **Majors (7)**: EURUSD, GBPUSD, USDJPY, AUDUSD, USDCAD, USDCHF, NZDUSD
      - **Crosses (21)**: EURGBP, EURJPY, EURAUD, EURCAD, EURCHF, EURNZD, GBPJPY, GBPAUD, GBPCAD, GBPCHF, GBPNZD, AUDJPY, AUDCAD, AUDCHF, AUDNZD, CADJPY, CADCHF, CHFJPY, NZDJPY, NZDCAD, NZDCHF
    - If not, run `/run_discovery` for the missing pairs first.

2.  **Configure Portfolio**
    - Create/Edit `Analysis/portfolio_config.json`
    - List all 28 Symbols and their assigned strategy headers.
    - Set `MaxCurrencyRisk = 0.02` (2%).

3.  **Run Simulation**
    ```bash
    python Analysis/portfolio_simulator.py --config Analysis/portfolio_config.json
    ```

4.  **Analyze Report**
    - Review `Analysis/reports/portfolio_report.csv`
    - Check for "Rejected Trades" due to Currency Risk limits.
    - Validate that `Max Drawdown` for the *Portfolio* is lower than individual strategy drawdowns (correlation benefit).
