"""
Deployment Manager
Creates isolated, immutable snapshots of the trading system for production execution.
Usage: python deployment/deploy.py --config path/to/config.json --name USDJPY_Primary --version 1.0
"""
import shutil
import os
import argparse
import logging
from pathlib import Path
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).parent.parent

def ignore_cache(dir, files):
    return [f for f in files if f == '__pycache__' or f.endswith('.pyc')]

def create_launcher(build_dir: Path, config_filename: str):
    """
    Generates a main.py in the build directory that sets up the environment 
    and runs the Master Controller with the local config.
    """
    launcher_code = f"""\"\"\"
Production Launcher (Generated)
Build Timestamp: {datetime.now()}
\"\"\"
import sys
import json
import logging
import MetaTrader5 as mt5
from pathlib import Path

# Force local imports from this build directory
sys.path.insert(0, str(Path(__file__).parent))

from live.master_controller import MasterController

# Logging Setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("execution.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def main():
    logger.info("Initializing Production Build...")
    
    # Load Config
    try:
        with open("{config_filename}", 'r') as f:
            config = json.load(f)
            # Normalize config to list if single object
            if isinstance(config, dict) and 'strategy' in config:
                 # Wrap single config in list for MasterController or extract pertinent list
                 # Assuming config file structure. For now, let's wrap logic.
                 # If config file is the standard strategy_config.json structure:
                 # We construct the master controller input manually or expect a list.
                 # Let's assume we pass the config directly if it's a list, or wrapped.
                 pass
    except Exception as e:
        logger.critical(f"Failed to load config: {{e}}")
        return

    # Initialize MT5
    if not mt5.initialize():
        logger.error("MT5 Initialization failed.")
        return

    try:
        # Check if config is a single strategy or list
        if isinstance(config, dict):
            # Adapt single config to MasterController expectation (List[Dict])
            # We map the standard strategy config keys to what MasterController needs
            # MasterController expects: symbol, timeframe, trigger, confirmation, baseline, exit
            # Our json usually has 'strategy': { ... }, 'backtest': { ... }
            
            s_conf = config.get('strategy', config)
            b_conf = config.get('backtest', {{}})
            
            # Merge minimal requirements
            strat_config = {{
                "symbol": b_conf.get('symbol', "USDJPY"), # Default or from backtest section
                "timeframe": b_conf.get('timeframe', "H1"),
                "trigger": s_conf.get('trigger', {{}}),
                "confirmation": s_conf.get('confirmation', {{}}),
                "baseline": s_conf.get('baseline', {{}}),
                "exit": s_conf.get('exit', {{}})
            }}
            portfolio = [strat_config]
        elif isinstance(config, list):
            portfolio = config
        else:
            logger.error("Invalid config format.")
            return

        logger.info(f"Starting Master Controller with {{len(portfolio)}} strategies.")
        controller = MasterController(portfolio)
        controller.start()
        
    except Exception as e:
        logger.critical(f"Runtime Error: {{e}}")
    finally:
        mt5.shutdown()

if __name__ == "__main__":
    main()
"""
    with open(build_dir / "main.py", 'w') as f:
        f.write(launcher_code)

def deploy(config_path: str, name: str, version: str):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    build_name = f"{name}_v{version}_{ts}"
    build_dir = PROJECT_ROOT / "production_builds" / build_name
    
    logger.info(f"Creating build: {build_name}")
    
    if build_dir.exists():
        logger.warning(f"Build directory {build_dir} exists. Overwriting.")
        shutil.rmtree(build_dir)
    
    build_dir.mkdir(parents=True)
    
    # 1. Copy Core Modules
    modules = [
        ("bridge", "bridge"),
        ("execution", "execution"),
        ("live", "live"),
        ("StrategyFactory/strategies", "StrategyFactory/strategies") 
        # Note: MasterController imports from StrategyFactory.strategies.trix_aroon_ema
        # We need to maintain that path or refactor import.
        # MasterController has: from StrategyFactory.strategies.trix_aroon_ema import ...
        # So we must replicate directory structure "StrategyFactory/strategies"
    ]
    
    for src_rel, dst_rel in modules:
        src_path = PROJECT_ROOT / src_rel
        dst_path = build_dir / dst_rel
        if src_path.exists():
            shutil.copytree(src_path, dst_path, ignore=ignore_cache)
        else:
            logger.error(f"Source module not found: {src_path}")

    # 2. Copy Config
    src_config = Path(config_path)
    if src_config.exists():
        shutil.copy(src_config, build_dir / "config.json")
    else:
        logger.error(f"Config file not found: {config_path}")
        return

    # 3. Create Launcher
    create_launcher(build_dir, "config.json")
    
    # 4. Create Run Scripts (Batch)
    bat_content = f"""@echo off
set PYTHONPATH=%CD%
python main.py
pause
"""
    with open(build_dir / "run.bat", 'w') as f:
        f.write(bat_content)
        
    logger.info(f"✅ Build Successful: {build_dir}")
    logger.info("To execute: Run 'run.bat' inside the build folder.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, help="Path to strategy config json")
    parser.add_argument("--name", required=True, help="Name of the deployment (e.g. USDJPY_Fund)")
    parser.add_argument("--version", default="1.0", help="Version tag")
    
    args = parser.parse_args()
    
    deploy(args.config, args.name, args.version)
