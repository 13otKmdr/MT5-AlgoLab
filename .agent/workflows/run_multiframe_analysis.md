---
description: Run discovery and Portfolio verification across multiple timeframes (M5 to D1).
---
# Multi-Timeframe Analysis Workflow

This workflow extends the Deep Discovery and Portfolio Validation across the temporal dimension.

1.  **Prepare Timeframe List**
    - Target: `M5`, `M15`, `M30`, `H1`, `H4`, `D1`

2.  **Execute Discovery Loop**
    - For each `TF` in List:
        - Update Config to `TF`
        - Run `python DiscoveryEngine/main_nnfx.py`
        - Log best candidates.

3.  **Execute Portfolio Stress Test**
    - For each `TF` in List:
        - Run `python Analysis/portfolio_simulator.py --timeframe TF`
        - Verify if the "Portfolio Effect" (Risk Reduction) holds true at lower timeframes (correlation often increases in lower TFs).

4.  **Consolidate Report**
    - Identify the "Golden Timeframe" where Sharpe Ratio is maximized and Drawdown is minimized.
