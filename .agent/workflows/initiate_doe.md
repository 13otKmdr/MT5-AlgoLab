---
description: Initialize the DOE architecture for the MT5-PortfolioStrategy on the VPS
---

This workflow sets up the DOE (Directives-Orchestration-Execution) architecture for the MT5-PortfolioStrategy package, enabling Antigravity to operate autonomously on the VPS.

## Prerequisites
- VPS has Python 3.10+ installed
- MT5-PortfolioStrategy folder is deployed to VPS
- MetaTrader 5 is installed and configured

## Workflow Steps

// turbo-all
1. Navigate to the MT5-PortfolioStrategy directory
   ```powershell
   cd C:\AlgoLab\MT5-PortfolioStrategy
   ```

// turbo-all
2. Create the DOE directory structure
   ```powershell
   mkdir -Force directives, execution, .tmp, output, logs
   ```

// turbo-all
3. Create the GEMINI.md orchestrator instructions
   Write `GEMINI.md` with the following content:
   ```markdown
   # Agent Instructions: Portfolio Orchestrator

   > This file configures Antigravity as the Portfolio Orchestrator on the VPS.

   **Role:** You are the Portfolio Orchestrator—managing the execution and monitoring of the MT5 trading strategy.

   ## Core Architecture: The DOE Model

   ### D — Directives
   **Source:** `directives/*.md`
   - SOPs for portfolio management, trade execution, and error handling

   ### O — Orchestration (YOU)
   - Monitor portfolio health
   - Execute trades via `execution/` scripts
   - Handle errors with self-annealing

   ### E — Execution
   **Source:** `execution/*.py`
   - All trade logic runs through deterministic Python scripts
   - Use the existing `portfolio/` module for MT5 connectivity

   ## Operating Principles

   1. **Never trade manually** — All trades go through `portfolio.executor`
   2. **Self-Anneal** — Fix errors, update directives to prevent recurrence
   3. **Log Everything** — Check `logs/` for issues

   ## Key Commands

   ### Start Portfolio (Paper)
   ```powershell
   python -m portfolio.executor --config config/portfolio_config.json
   ```

   ### Start Portfolio (Live)
   ```powershell
   python -m portfolio.executor --config config/portfolio_config.json --live
   ```

   ### Health Check
   ```powershell
   python execution/health_check.py
   ```
   ```

// turbo-all
4. Create the health check execution script
   Write `execution/health_check.py`:
   ```python
   """
   execution/health_check.py
   Verifies MT5 connectivity and portfolio readiness.
   """
   import sys
   import json
   from pathlib import Path

   def check_mt5():
       try:
           import MetaTrader5 as mt5
           if not mt5.initialize():
               return False, f"MT5 init failed: {mt5.last_error()}"
           info = mt5.account_info()
           mt5.shutdown()
           return True, f"Connected: {info.name} (Balance: {info.balance})"
       except ImportError:
           return False, "MetaTrader5 package not installed"
       except Exception as e:
           return False, str(e)

   def check_config():
       config_path = Path("config/portfolio_config.json")
       if not config_path.exists():
           return False, "Config not found"
       try:
           with open(config_path) as f:
               json.load(f)
           return True, "Config valid"
       except json.JSONDecodeError as e:
           return False, f"Invalid JSON: {e}"

   def main():
       print("🔍 VPS Health Check")
       print("=" * 40)
       
       results = []
       for name, check in [("MT5", check_mt5), ("Config", check_config)]:
           ok, msg = check()
           status = "✅" if ok else "❌"
           print(f"{status} {name}: {msg}")
           results.append(ok)
       
       print("=" * 40)
       if all(results):
           print("🎉 All checks passed!")
           return 0
       else:
           print("⚠️ Some checks failed.")
           return 1

   if __name__ == "__main__":
       sys.exit(main())
   ```

// turbo-all
5. Create the portfolio management directive
   Write `directives/portfolio_management.md`:
   ```markdown
   # Portfolio Management Directive

   ## Goal
   Run and monitor the multi-currency portfolio strategy on the VPS.

   ## Inputs
   - `config/portfolio_config.json` — Strategy configuration
   - MT5 terminal running and logged in

   ## Execution
   1. Run `execution/health_check.py` to verify connectivity
   2. Start portfolio via `python -m portfolio.executor`
   3. Monitor `logs/portfolio_executor.log` for issues

   ## Error Handling
   - If MT5 disconnects, restart terminal and re-run executor
   - If a symbol fails, check `logs/` for details
   - Update this directive with any new failure modes

   ## Outputs
   - Trade logs in `output/`
   - System logs in `logs/`
   ```

// turbo-all
6. Install Python dependencies
   run_command(CommandLine="pip install -r requirements.txt", Cwd="C:\\AlgoLab\\MT5-PortfolioStrategy", SafeToAutoRun=true, WaitMsBeforeAsync=120000)

// turbo-all
7. Verify the DOE initialization
   run_command(CommandLine="python execution/health_check.py", Cwd="C:\\AlgoLab\\MT5-PortfolioStrategy", SafeToAutoRun=true, WaitMsBeforeAsync=10000)

## Post-Initialization

Once initialized, the Antigravity instance can:
- Use `/run_portfolio` to start trading
- Use `execution/health_check.py` to diagnose issues
- Follow directives in `directives/` for operational procedures
