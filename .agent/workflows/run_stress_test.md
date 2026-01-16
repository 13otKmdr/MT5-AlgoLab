---
description: Automated workflow for running strategy stress tests
---

# Run Strategy Stress Test

This workflow verifies the robustness of a strategy by testing it across a basket of Major Forex pairs, Crosses, Gold, and Crypto.

1. **Select Strategy Configuration**
   Identify the configuration file you want to test (e.g., `StrategyFactory/config/usdjpy_prototype.json`).
   // turbo
   ```powershell
   Write-Host "Defaulting to USDJPY Prototype..."
   ```

2. **Run Stress Test**
   Execute the stress test runner.
   // turbo
   ```powershell
   python StrategyFactory/run_stress_test.py --config StrategyFactory/config/usdjpy_prototype.json
   ```

3. **Analyze Robustness**
   Review the summary table. A robust strategy should be profitable on correlated pairs (e.g., if it works on USDJPY, it should likely work on EURJPY or GBPJPY).
