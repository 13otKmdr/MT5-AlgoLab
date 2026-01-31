@echo off
REM ============================================================
REM H4 Portfolio - Live Trading Launcher
REM ============================================================
REM Double-click this file to start live trading with the
REM 4-strategy H4 portfolio
REM ============================================================

title H4 Portfolio - Live Trading

echo.
echo ============================================================
echo   H4 PORTFOLIO - LIVE TRADING SYSTEM
echo ============================================================
echo.
echo   Strategies: EURCAD, USDMXN, NZDUSD, NZDJPY
echo   Timeframe: H4 (4-Hour)
echo   Portfolio Sharpe: 4.68
echo.
echo ============================================================
echo.

REM Change to MT5-AlgoLab directory
cd /d "%~dp0"

REM Check if MT5 is running
echo [1/4] Checking MT5 Terminal...
tasklist /FI "IMAGENAME eq terminal64.exe" 2>NUL | find /I /N "terminal64.exe">NUL
if "%ERRORLEVEL%"=="0" (
    echo   [OK] MT5 Terminal is running
) else (
    echo   [WARNING] MT5 Terminal not detected!
    echo   Please start MT5 Terminal before running live trading.
    echo.
    pause
    exit /b 1
)

REM Check Python availability
echo.
echo [2/4] Checking Python environment...
python --version >NUL 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo   [ERROR] Python not found!
    echo   Please install Python 3.9+ or activate your environment.
    pause
    exit /b 1
) else (
    echo   [OK] Python is available
)

REM Verify portfolio config exists
echo.
echo [3/4] Verifying portfolio configuration...
if exist "production_builds\h4_portfolio_4strategies\portfolio_config.json" (
    echo   [OK] Portfolio config found
) else (
    echo   [ERROR] Portfolio config not found!
    echo   Expected: production_builds\h4_portfolio_4strategies\portfolio_config.json
    pause
    exit /b 1
)

REM Start live trading
echo.
echo [4/4] Starting live trading system...
echo.
echo ============================================================
echo   LIVE TRADING ACTIVE
echo ============================================================
echo.
echo   Press Ctrl+C to stop trading
echo.
echo ============================================================
echo.

python live\run_h4_portfolio.py --portfolio production_builds\h4_portfolio_4strategies\portfolio_config.json

REM If script exits, show error
echo.
echo ============================================================
echo   Trading system stopped
echo ============================================================
echo.
pause
