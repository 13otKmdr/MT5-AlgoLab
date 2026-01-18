# 🚢 AlgoLab VPS Deployment Guide

## 1. Transfer Files
Copy the entire `MT5-AlgoLab` folder to your VPS.
Recommend checking that `output/distribution_portfolio_*.json` exists.

## 2. Install Prerequisites
1.  **Install Python 3.10+**: Download from python.org. Check "Add Python to PATH" during installation.
2.  **Install MetaTrader 5**: Install and login to your account.
3.  **Configure MT5**:
    -   Go to Tools -> Options -> Expert Advisors.
    -   Check "Allow Algo Trading".
    -   Check "Allow DLL imports".
    -   Disable "Account disabled protection" if needed.

## 3. Run Setup Script
Open PowerShell as Administrator in the folder:
```powershell
.\setup_vps.ps1
```
This will install all required Python libraries.

## 4. Launch Portfolio
To verify connectivity (no trades will be placed):
```powershell
.\run_portfolio.ps1
```

To START LIVE TRADING:
```powershell
.\run_portfolio.ps1 -Live
```

## 5. Monitoring
-   Keep the terminal window open.
-   Check `portfolio_executor.log` for details.
-   If you restart the VPS, repeat step 4.
