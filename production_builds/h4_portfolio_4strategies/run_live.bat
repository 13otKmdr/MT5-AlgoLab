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

REM Stay in current directory (this folder is standalone)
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
if exist "portfolio_config.json" (
    echo   [OK] Portfolio config found
) else (
    echo   [ERROR] Portfolio config not found!
    echo   Expected: portfolio_config.json (in this folder)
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

python main.py

REM Check if Python script had an error
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ============================================================
    echo   ERROR: Trading system exited with error code %ERRORLEVEL%
    echo ============================================================
    echo.
    echo   Check the error message above.
    echo.
    echo   Press any key to close this window...
    pause >nul
    exit /b %ERRORLEVEL%
)

REM If script exits normally
echo.
echo ============================================================
echo   Trading system stopped normally
echo ============================================================
echo.
echo   Press any key to close this window...
pause >nul
