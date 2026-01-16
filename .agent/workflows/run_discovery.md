---
description: Automated workflow for running the Discovery Engine
---

# Run Discovery Engine

This workflow updates the configuration and runs the Discovery Engine to find new strategy candidates.

1. **Verify Environment**
   Ensure MT5 is running and you have the necessary python dependencies.
   ```powershell
   python conversion/check_env.py # Optional health check
   ```

2. **Configure Discovery**
   Edit `DiscoveryEngine/config/strategies.json` to set your target symbols and timeframe.
   // turbo
   ```powershell
   # You can create a specialized config here if needed
   # For now, we assume the default config is providing the inputs
   Write-Host "Using default strategy config..."
   ```

3. **Run Discovery Engine**
   Execute the main discovery script.
   // turbo
   ```powershell
   python DiscoveryEngine/main.py
   ```

4. **Review Results**
   Check the database or JSON output for results.
   // turbo
   ```powershell
   Get-Content DiscoveryEngine/database/candidates.json -ErrorAction SilentlyContinue
   ```
