"""
H4 Portfolio Live Trading Runner
Manages 4 validated H4 strategies: EURCAD, USDMXN, NZDUSD, NZDJPY
"""
import sys
import time
import json
import logging
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "StrategyFactory"))

from bridge.mt5_client import MT5Client
import MetaTrader5 as mt5

# Setup Logging
log_file = Path(__file__).parent / "h4_portfolio_trading.log"
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class H4PortfolioRunner:
    """Live trading runner for 4-strategy H4 portfolio"""
    
    def __init__(self, portfolio_config_path: str):
        self.portfolio_config_path = portfolio_config_path
        self.portfolio_config = self._load_portfolio_config()
        self.strategies = self._load_strategies()
        self.mt5_client = MT5Client()
        
        # Risk tracking
        self.currency_exposure = {}
        self.daily_pnl = 0.0
        self.daily_trades = 0
        
        logger.info("=" * 60)
        logger.info("H4 PORTFOLIO LIVE TRADER INITIALIZED")
        logger.info("=" * 60)
        logger.info(f"Strategies loaded: {len(self.strategies)}")
        for strategy in self.strategies:
            logger.info(f"  - {strategy['symbol']}: {strategy['strategy_name']}")
        logger.info("=" * 60)
    
    def _load_portfolio_config(self):
        """Load portfolio configuration"""
        config_path = Path(self.portfolio_config_path)
        if not config_path.exists():
            raise FileNotFoundError(f"Portfolio config not found: {config_path}")
        
        with open(config_path, 'r') as f:
            return json.load(f)
    
    def _load_strategies(self):
        """Load individual strategy configurations"""
        strategies = []
        portfolio_dir = Path(self.portfolio_config_path).parent
        
        for strategy_info in self.portfolio_config['strategies']:
            if not strategy_info['enabled']:
                logger.info(f"Skipping disabled strategy: {strategy_info['config_file']}")
                continue
            
            config_path = portfolio_dir / strategy_info['config_file']
            with open(config_path, 'r') as f:
                strategy_config = json.load(f)
                strategies.append(strategy_config)
        
        return strategies
    
    def run(self):
        """Main trading loop"""
        if not self.mt5_client.connect():
            logger.error("Failed to connect to MT5")
            return
        
        logger.info("=" * 60)
        logger.info("LIVE TRADING STARTED")
        logger.info("=" * 60)
        logger.info(f"Timeframe: {self.portfolio_config['global_settings']['timeframe']}")
        logger.info(f"Max concurrent positions: {self.portfolio_config['global_settings']['max_concurrent_positions']}")
        logger.info(f"Risk per trade: {self.portfolio_config['risk_management']['risk_per_trade_pct']}%")
        logger.info("=" * 60)
        logger.info("")
        logger.info("MONITORING... (Press Ctrl+C to stop)")
        logger.info("")
        
        try:
            cycle_count = 0
            while True:
                cycle_count += 1
                self._process_cycle(cycle_count)
                
                # Check every 5 minutes (for H4, signals only happen on bar close)
                time.sleep(300)  # 5 minutes
                
        except KeyboardInterrupt:
            logger.info("")
            logger.info("=" * 60)
            logger.info("Live trading stopped by user")
            logger.info("=" * 60)
        except Exception as e:
            logger.error(f"Error in trading loop: {e}", exc_info=True)
        finally:
            self.mt5_client.disconnect()
    
    def _process_cycle(self, cycle_num):
        """Process one monitoring cycle"""
        logger.info(f"[Cycle {cycle_num}] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Check existing positions
        all_positions = mt5.positions_get()
        if all_positions:
            logger.info(f"  Open positions: {len(all_positions)}")
            for pos in all_positions:
                logger.info(f"    {pos.symbol}: {pos.type_name} | P&L: {pos.profit:.2f}")
        else:
            logger.info(f"  No open positions")
        
        # Check account info
        account_info = mt5.account_info()
        if account_info:
            logger.info(f"  Balance: ${account_info.balance:.2f} | Equity: ${account_info.equity:.2f}")
        
        # Monitor each strategy
        for strategy in self.strategies:
            symbol = strategy['symbol']
            
            # Check if symbol has open position
            symbol_positions = [p for p in all_positions if p.symbol == symbol]
            
            if symbol_positions:
                logger.info(f"  [{symbol}] Position active - monitoring")
            else:
                logger.info(f"  [{symbol}] No position - waiting for signal")
        
        logger.info("")
    
    def check_currency_exposure(self, symbol):
        """Check if opening position would exceed currency limits"""
        # This is a placeholder - implement based on risk_limits.json
        risk_limits = self.portfolio_config.get('risk_management', {})
        max_exposure = risk_limits.get('max_exposure_per_currency_pct', 6.0)
        
        # Extract currencies from symbol (e.g., EURCAD -> EUR, CAD)
        # For now, return True (allowed)
        return True
    
    def check_daily_limits(self):
        """Check if daily trade/loss limits exceeded"""
        risk_mgmt = self.portfolio_config['risk_management']
        
        # Check daily trades
        max_daily_trades = self.portfolio_config['global_settings'].get('max_daily_trades', 8)
        if self.daily_trades >= max_daily_trades:
            logger.warning(f"Daily trade limit reached: {self.daily_trades}/{max_daily_trades}")
            return False
        
        # Check daily loss limit
        if risk_mgmt.get('emergency_stop', {}).get('enabled', True):
            daily_loss_limit = risk_mgmt['emergency_stop'].get('daily_loss_limit_pct', 5.0)
            account_info = mt5.account_info()
            if account_info:
                daily_loss_pct = (self.daily_pnl / account_info.balance) * 100
                if daily_loss_pct < -daily_loss_limit:
                    logger.error(f"EMERGENCY STOP: Daily loss limit exceeded ({daily_loss_pct:.2f}%)")
                    return False
        
        return True


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="H4 Portfolio Live Trading")
    parser.add_argument(
        '--portfolio',
        default='production_builds/h4_portfolio_4strategies/portfolio_config.json',
        help='Path to portfolio configuration'
    )
    args = parser.parse_args()
    
    try:
        trader = H4PortfolioRunner(args.portfolio)
        trader.run()
    except Exception as e:
        logger.error(f"Failed to start trading: {e}", exc_info=True)
        input("Press Enter to exit...")
