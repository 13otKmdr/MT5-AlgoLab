import os
import sys
import socket
import logging
from execution.logger import setup_logger

# Setup Logger
logger = setup_logger("health_check")

def check_structure():
    """Verify essential directories exist."""
    required_dirs = [
        "execution",
        "directives",
        "output",
        ".tmp",
        "directives/_templates",
        "memory/pairs",
        "output/runs"
    ]
    
    missing = []
    for d in required_dirs:
        if not os.path.exists(d):
            missing.append(d)
            
    if missing:
        logger.error(f"❌ Missing directories: {missing}")
        return False
    
    logger.info("✅ Directory structure verified")
    return True

def check_internet():
    """Verify internet connectivity (Google DNS)."""
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=3)
        logger.info("✅ Internet connectivity verified")
        return True
    except OSError:
        logger.error("❌ No internet connection")
        return False

def check_mt5_path():
    """Verify common MT5 installation paths."""
    # Common paths to check (can be expanded)
    common_paths = [
        r"C:\Program Files\MetaTrader 5\terminal64.exe",
        r"C:\Program Files (x86)\MetaTrader 5\terminal64.exe"
    ]
    
    found = False
    for path in common_paths:
        if os.path.exists(path):
            found = True
            logger.info(f"✅ MT5 Terminal found at: {path}")
            break
            
    if not found:
        logger.warning("⚠️ MT5 Terminal not found in standard paths (this might be okay if using custom path)")
    
    return found

def run_checks():
    logger.info("🏥 Starting System Health Check...")
    
    checks = [
        check_structure(),
        check_internet(),
        check_mt5_path()
    ]
    
    if all(checks):
        logger.info("🚀 SYSTEM HEALTHY. Ready for operation.")
        return True
    else:
        logger.error("🛑 SYSTEM ISSUES DETECTED. See logs above.")
        return False

if __name__ == "__main__":
    success = run_checks()
    sys.exit(0 if success else 1)
