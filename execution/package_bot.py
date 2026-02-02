"""
Build Production Bot
Packaging script to create a standalone distribution of the strategy.
"""
import shutil
import json
import logging
from pathlib import Path
from datetime import datetime
import argparse

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

BUILD_DIR = Path("production_builds")
LIB_DIR = "lib"
CONFIG_DIR = "config"

def create_build_structure(dataset_name: str):
    """Create directory structure for the build"""
    build_path = BUILD_DIR / dataset_name
    
    if build_path.exists():
        logger.info(f"Removing existing build at {build_path}")
        shutil.rmtree(build_path)
        
    build_path.mkdir(parents=True)
    (build_path / LIB_DIR).mkdir()
    (build_path / CONFIG_DIR).mkdir()
    
    logger.info(f"Created build structure at {build_path}")
    return build_path

def copy_dependencies(build_path: Path):
    """Copy and transform dependency files"""
    
    root = Path.cwd()
    
    # 1. Indicators Library
    src_ind = root / "DiscoveryEngine" / "indicators" / "library.py"
    dst_ind = build_path / LIB_DIR / "indicators.py"
    shutil.copy2(src_ind, dst_ind)
    logger.info("Copied IndicatorLibrary -> lib/indicators.py")
    
    # 2. MT5 Client
    src_mt5 = root / "DiscoveryEngine" / "bridge" / "mt5_client.py"
    dst_mt5 = build_path / LIB_DIR / "mt5_client.py"
    
    with open(src_mt5, 'r') as f:
        content = f.read()

    # Removing socket client import
    content = content.replace("from DiscoveryEngine.bridge.socket_client import SocketClient", "")
    
    # Removing IndicatorRegistry import block (multi-line)
    # Using exact string match from file content
    content = content.replace("try:\n    from DiscoveryEngine.indicators.registry import IndicatorRegistry\nexcept ImportError:\n    from indicators.registry import IndicatorRegistry", "")
    
    # Removing usage
    content = content.replace("self.socket_client = SocketClient()", "")
    content = content.replace("self.socket_client.disconnect()", "")
    content = content.replace("IndicatorRegistry.load_all()", "pass")
    
    # Clean up empty lines created by replacements (optional, but nice)
    # content = content.replace("\n\n\n", "\n")

    with open(dst_mt5, 'w') as f:
        f.write(content)

    logger.info("Copied & Patched MT5Client -> lib/mt5_client.py")
    
    # 3. Dynamic Strategy
    # We need to modify imports since directory structure changes
    src_strat = root / "StrategyFactory" / "strategies" / "dynamic_strategy.py"
    dst_strat = build_path / LIB_DIR / "strategy.py"
    
    with open(src_strat, 'r') as f:
        content = f.read()
        
    # Modifications
    # Remove sys.path hacks
    lines = content.splitlines()
    new_lines = []
    skip = False
    for line in lines:
        if "sys.path.insert" in line:
            continue
        if "from indicators_library import IndicatorLibrary" in line:
            new_lines.append("from .indicators import IndicatorLibrary")
        elif "from bridge.mt5_client" in line:
             new_lines.append("from .mt5_client import MT5Client")
        else:
            new_lines.append(line)
            
    with open(dst_strat, 'w') as f:
        f.write("\n".join(new_lines))
        
    logger.info("Copied & Patched DynamicStrategy -> lib/strategy.py")
    
    # Create __init__.py for lib
    (build_path / LIB_DIR / "__init__.py").touch()
    
    
def bundle_strategies(build_path: Path, filtered_file: Path):
    """Copy filtered strategies to config"""
    dst = build_path / CONFIG_DIR / "strategies.json"
    shutil.copy2(filtered_file, dst)
    logger.info(f"Bundled strategies -> config/strategies.json")
    

def generate_main(build_path: Path):
    """Generate the main execution script"""
    
    content = """\"\"\"
Production Bot Entry Point
\"\"\"
import time
import json
import logging
import argparse
from pathlib import Path
from datetime import datetime
import pandas as pd

# Local imports
from lib.mt5_client import MT5Client
from lib.strategy import DynamicNNFXStrategy

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("bot.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class ProductionBot:
    def __init__(self, config_path: str, dry_run: bool = False):
        self.config_path = Path(config_path)
        self.dry_run = dry_run
        self.strategies = []
        self.client = None
        self.active_strategies = {} # symbol -> strategy_instance
        
    def load_config(self):
        with open(self.config_path, 'r') as f:
            data = json.load(f)
            self.strategies = data['strategies']
        logger.info(f"Loaded {len(self.strategies)} strategies from config")
        
    def connect(self):
        self.client = MT5Client()
        if not self.client.connect():
            logger.error("Failed to connect to MT5")
            return False
        return True
        
    def initialize_strategies(self):
        for s_config in self.strategies:
            symbol = s_config['symbol']
            try:
                # Assuming 1 strategy per symbol for now
                strategy = DynamicNNFXStrategy(s_config)
                self.active_strategies[symbol] = strategy
                logger.info(f"Initialized strategy for {symbol}: {strategy.get_strategy_info()['name']}")
                
                # Check symbol in MT5
                # self.client.check_symbol(symbol) ... (Use client methods)
                
            except Exception as e:
                logger.error(f"Failed to init strategy for {symbol}: {e}")
                
    def run_loop(self):
        logger.info(f"Starting Bot Loop (Dry Run: {self.dry_run})... Press Ctrl+C to stop.")
        
        try:
            while True:
                # 1. Get List of Symbols
                symbols = list(self.active_strategies.keys())
                
                # 2. Iterate
                for symbol in symbols:
                    strategy = self.active_strategies[symbol]
                    tf = strategy.config['timeframe'] # e.g. "H1"
                    
                    # Get Data
                    # We need enough bars for indicators (e.g. 200-500)
                    bars = 500 
                    data = self.client.get_price_data(symbol, tf, bars)
                    
                    if data is None:
                        logger.warning(f"No data for {symbol}")
                        continue
                        
                    # Calculate Indicators
                    strategy.calculate_indicators(data)
                    
                    # Check Logic (Last closed candle = index -2? or -1?)
                    # Realtime: Index -1 is the just-completed candle. Index 0 is building?
                    # DataFrame from get_price_data usually has latest CLOSED candles? 
                    # Wrapper usually returns open/high/low/close of *completed* bars?
                    # Depending on get_historical_rates implementation.
                    # Standard MT5 copy_rates_from returns past bars. 
                    # Usually last row is valid closed candle if we ask for it correctly.
                    
                    idx = len(data) - 1
                    
                    # Check Entry
                    signal = strategy.get_entry_signal(idx)
                    
                    if signal:
                        logger.info(f"SIGNAL DETECTED: {symbol} - BUY/SELL Logic needed in Strategy")
                        # get_entry_signal returns boolean. Direction is internal? 
                        # DynamicStrategy uses get_entry_signal -> True.
                        # We need to know Direction.
                        
                        # Inspect C1/Trigger
                        # Re-calculate to be sure? Strategy object holds state.
                        # Dirty hack: Check data buffer
                        c1_val = strategy.c1_data[idx]
                        
                        direction = 0
                        if c1_val == 1: direction = 1
                        if c1_val == -1: direction = -1
                        
                        if direction != 0:
                            entry_price = data['close'].iloc[idx]
                            sl, tp = strategy.get_exit_levels(entry_price, idx)
                            
                            logger.info(f"  >>> TRADE: {symbol} Dir: {direction} @ {entry_price} SL: {sl:.5f} TP: {tp:.5f}")
                            
                            if not self.dry_run:
                                # Execute Order
                                # self.client.open_order(...)
                                pass
                                
                # Sleep
                time.sleep(10) # Simple loop
                
        except KeyboardInterrupt:
            logger.info("Stopping Bot...")
        finally:
            if self.client:
                self.client.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/strategies.json")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    
    bot = ProductionBot(args.config, args.dry_run)
    bot.load_config()
    if bot.connect():
        bot.initialize_strategies()
        bot.run_loop()

"""
    with open(build_path / "main.py", 'w') as f:
        f.write(content)
    logger.info("Generated main.py")


def generate_scripts(build_path: Path):
    """Generate run scripts and requirements"""
    
    # Run.bat
    with open(build_path / "run_bot.bat", 'w') as f:
        f.write("@echo off\n")
        f.write("python main.py --dry-run\n")
        f.write("pause\n")
        
    # Requirements
    with open(build_path / "requirements.txt", 'w') as f:
        f.write("MetaTrader5\n")
        f.write("pandas\n")
        f.write("numpy\n")
        f.write("ta\n") # Dependency of indicators library if used, or just numpy/pandas
        
    logger.info("Generated run scripts")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True, help="e.g. spot_fx_tier2_H1")
    args = parser.parse_args()
    
    # Configs
    candidates_file = Path(f"StrategyFactory/candidates/{args.dataset}_filtered.json")
    if not candidates_file.exists():
        logger.error(f"Candidates file not found: {candidates_file}")
        return

    # 1. Structure
    build_path = create_build_structure(args.dataset)
    
    # 2. Dependencies
    copy_dependencies(build_path)
    
    # 3. Bundle Config
    bundle_strategies(build_path, candidates_file)
    
    # 4. Main Script
    generate_main(build_path)
    
    # 5. Helpers
    generate_scripts(build_path)
    
    logger.info("-" * 50)
    logger.info(f"BUILD COMPLETE: {build_path}")
    logger.info("-" * 50)

if __name__ == "__main__":
    main()
