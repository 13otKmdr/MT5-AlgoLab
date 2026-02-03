"""
23-Pair Multi-Strategy Portfolio Executor
Orchestrates finding signals and executing trades for the full portfolio
with 2% currency exposure limits.
"""
import sys
import json
import time
import logging
import argparse
from pathlib import Path
from typing import Dict, List
import pandas as pd
import MetaTrader5 as mt5

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "DiscoveryEngine"))

from DiscoveryEngine.bridge.mt5_client import MT5Client
from StrategyFactory.strategies.dynamic_strategy import DynamicNNFXStrategy
from StrategyFactory.risk.exposure_manager import ExposureManager
from StrategyFactory.risk.rebalancing_engine import RebalancingEngine, RebalanceTrigger
from StrategyFactory.risk.rebalance_logging import RebalanceLogger

# Configure logging
log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)

logger = logging.getLogger("PortfolioExecutor")

class PortfolioExecutor:
    def __init__(self, config_path: str, live_mode: bool = False, enable_rebalancing: bool = False):
        self.config = self._load_config(config_path)
        self.live_mode = live_mode
        self.enable_rebalancing = enable_rebalancing
        self.strategies: Dict[str, DynamicNNFXStrategy] = {}
        self.exposure_manager = ExposureManager(max_risk_per_currency=0.02)
        self.mt5_client = MT5Client()
        self.symbols = []

        # Rebalancing components
        self.rebalancing_engine = None
        self.rebalance_logger = None
        self.last_rebalance_time = None

        if self.enable_rebalancing:
            self._init_rebalancing()

        self._init_strategies()
        
    def _load_config(self, path: str) -> dict:
        with open(path, 'r') as f:
            return json.load(f)
            
    def _init_strategies(self):
        """Initialize strategy instances from config"""
        logger.info(f"Initializing {len(self.config['strategies'])} strategies...")
        for strat_cfg in self.config['strategies']:
            symbol = strat_cfg['symbol']
            self.strategies[symbol] = DynamicNNFXStrategy(strat_cfg)
            self.symbols.append(symbol)
            logger.info(f"Loaded {symbol}: {strat_cfg['trigger']['name']} + {strat_cfg['confirmation']['name']}")

    def _init_rebalancing(self):
        """Initialize rebalancing engine and logger"""
        rebalancing_config = self.config.get('rebalancing', {})

        # Initialize rebalancing engine with config parameters
        self.rebalancing_engine = RebalancingEngine(
            min_weight_change=rebalancing_config.get('min_weight_change', 0.05),
            max_single_strategy_weight=rebalancing_config.get('max_single_strategy_weight', 0.30),
            correlation_penalty_weight=rebalancing_config.get('correlation_penalty_weight', 0.2),
            performance_weight=rebalancing_config.get('performance_weight', 0.8),
            min_trades_for_rebalance=rebalancing_config.get('min_trades_for_rebalance', 20)
        )

        # Initialize rebalancing logger
        log_dir = rebalancing_config.get('log_dir', 'output/rebalancing_logs')
        self.rebalance_logger = RebalanceLogger(log_dir=log_dir)

        logger.info("Rebalancing mode enabled")
            
    def connect(self) -> bool:
        """Connect to MT5"""
        if self.mt5_client.connect():
            logger.info(f"Connected to MT5. Account: {self.mt5_client.get_account_info().get('login')}")
            return True
        return False

    def _check_rebalance_needed(self) -> bool:
        """Check if rebalancing is needed based on configuration"""
        if not self.enable_rebalancing or not self.rebalancing_engine:
            return False

        rebalancing_config = self.config.get('rebalancing', {})
        trigger_type = rebalancing_config.get('trigger_type', 'manual')

        # Manual trigger - only rebalance when explicitly called
        if trigger_type == 'manual':
            return False

        # Scheduled rebalancing
        if trigger_type == 'scheduled':
            if self.last_rebalance_time is None:
                return True

            interval_hours = rebalancing_config.get('interval_hours', 168)  # Default 1 week
            hours_since_rebalance = (time.time() - self.last_rebalance_time) / 3600

            if hours_since_rebalance >= interval_hours:
                logger.info(f"Scheduled rebalancing triggered ({hours_since_rebalance:.1f} hours since last)")
                return True

        # Threshold-based rebalancing would go here
        # For now, return False as it requires performance tracking

        return False

    def _get_strategy_metrics(self) -> List[Dict]:
        """
        Get performance metrics for all strategies.

        Returns a list of strategy dicts with performance data.
        This is a placeholder - in production, this would fetch from a performance database.
        """
        strategies = []
        for symbol, strategy in self.strategies.items():
            # Placeholder: In production, fetch actual metrics from database
            # For now, use equal weights as baseline
            strategies.append({
                'strategy_id': f"{symbol}_{strategy.config.get('trigger', {}).get('name', 'unknown')}",
                'symbol': symbol,
                'metrics': {
                    'win_rate': 0.55,  # Placeholder
                    'profit_factor': 1.5,  # Placeholder
                    'total_trades': 25,  # Placeholder
                    'max_drawdown': 0.10,  # Placeholder
                    'sharpe_ratio': 1.0  # Placeholder
                },
                'enabled': True
            })
        return strategies

    def rebalance_portfolio(self, trigger: RebalanceTrigger = RebalanceTrigger.MANUAL) -> bool:
        """
        Execute portfolio rebalancing.

        Args:
            trigger: Type of rebalancing trigger

        Returns:
            True if rebalancing was successful
        """
        if not self.enable_rebalancing or not self.rebalancing_engine or not self.rebalance_logger:
            logger.warning("Rebalancing not enabled or not initialized")
            return False

        try:
            portfolio_id = self.config.get('portfolio_id', 'unknown')

            # Log trigger
            self.rebalance_logger.log_rebalance_trigger(
                portfolio_id=portfolio_id,
                trigger_type=trigger.value
            )

            # Get strategy metrics
            strategies = self._get_strategy_metrics()

            # Get current weights from config
            current_weights = {}
            for strat_cfg in self.config.get('strategies', []):
                strategy_id = strat_cfg.get('strategy_id', f"{strat_cfg['symbol']}_strategy")
                current_weights[strategy_id] = strat_cfg.get('weight', 1.0 / len(self.config.get('strategies', [])))

            # Calculate optimal weights (correlation matrix optional for now)
            recommendation = self.rebalancing_engine.calculate_optimal_weights(
                strategies=strategies,
                correlation_matrix=None,  # Could add correlation analysis later
                current_weights=current_weights,
                trigger=trigger
            )

            # Log recommendation
            self.rebalance_logger.log_rebalance_recommendation(
                recommendation=recommendation,
                portfolio_config=self.config
            )

            # Check if rebalancing should proceed
            if not self.rebalancing_engine.should_rebalance(recommendation):
                self.rebalance_logger.log_rebalance_execution(
                    portfolio_id=portfolio_id,
                    executed=False,
                    executed_by="system",
                    notes="Rebalancing not recommended based on cost/benefit analysis"
                )
                return False

            # Apply rebalancing to config (paper mode - doesn't execute trades)
            updated_config = self.rebalancing_engine.apply_rebalancing(
                recommendation=recommendation,
                portfolio_config=self.config
            )

            # Update config
            self.config = updated_config

            # Log execution
            self.rebalance_logger.log_rebalance_execution(
                portfolio_id=portfolio_id,
                executed=True,
                executed_by="system",
                notes=f"Rebalanced {recommendation.strategies_adjusted} strategies"
            )

            # Update last rebalance time
            self.last_rebalance_time = time.time()

            logger.info(f"Portfolio rebalancing completed: {recommendation.get_summary()}")
            return True

        except Exception as e:
            logger.error(f"Rebalancing failed: {e}")
            if self.rebalance_logger:
                self.rebalance_logger.log_rebalance_error(
                    portfolio_id=self.config.get('portfolio_id', 'unknown'),
                    error=e,
                    context={'trigger': trigger.value}
                )
            return False

    def _calculate_lot_size(self, symbol: str, sl_pips: float, risk_percent: float = 0.02) -> float:
        """Calculate dynamic lot size based on equity and SL distance"""
        try:
            account_info = self.mt5_client.get_account_info()
            if not account_info:
                logger.error("Could not get account info for lot sizing")
                return 0.01

            equity = account_info.get('equity', 0.0)
            if equity <= 0:
                return 0.01

            symbol_info = mt5.symbol_info(symbol)
            if not symbol_info:
                return 0.01

            # Data from symbol
            tick_value = symbol_info.trade_tick_value
            tick_size = symbol_info.trade_tick_size
            min_vol = symbol_info.volume_min
            step_vol = symbol_info.volume_step
            point = symbol_info.point

            if tick_value <= 0 or tick_size <= 0:
                logger.warning(f"Invalid tick data for {symbol}. TV: {tick_value}, TS: {tick_size}")
                return min_vol

            # Risk calculation
            risk_amount = equity * risk_percent

            # SL Distance calculation
            # 1 pip = 10 points usually.
            sl_dist = sl_pips * point * 10

            sl_ticks = sl_dist / tick_size
            loss_per_lot = sl_ticks * tick_value

            if loss_per_lot <= 0:
                return min_vol

            lots = risk_amount / loss_per_lot

            # Round to step
            if step_vol > 0:
                steps = round(lots / step_vol)
                lots = steps * step_vol

            # Bounds check
            if lots < min_vol:
                logger.warning(f"Calculated lot {lots} < min {min_vol}. Using min.")
                return min_vol

            # Max volume check (optional but good practice)
            if symbol_info.volume_max and lots > symbol_info.volume_max:
                lots = symbol_info.volume_max

            return float(f"{lots:.2f}")

        except Exception as e:
            logger.error(f"Error calculating lot size: {e}")
            return 0.01
        
    def execute_trade(self, symbol: str, direction: int, sl_pips: float = 50.0):
        """Execute trade in MT5"""
        if not self.live_mode:
            logger.info(f"[PAPER] Would execute {symbol} {'BUY' if direction==1 else 'SELL'}")
            self.exposure_manager.register_trade(symbol, 0.01) # Register paper trade risk
            return True

        # Calculate lot size
        lot = self._calculate_lot_size(symbol, sl_pips, risk_percent=0.02)
        
        symbol_info = mt5.symbol_info(symbol)
        if not symbol_info:
            logger.error(f"Symbol info not found for {symbol}")
            return False

        price = mt5.symbol_info_tick(symbol).ask if direction == 1 else mt5.symbol_info_tick(symbol).bid
        point = symbol_info.point
        
        # SL/TP Calculation
        # Assuming SL pips passed from strategy (ATR based)
        sl_dist = sl_pips * point * 10 # 1 pip = 10 points
        sl = price - sl_dist if direction == 1 else price + sl_dist
        tp = price + sl_dist # 1:1 RR for now, or use strategy params
        
        # Determine filling mode
        filling_type = mt5.ORDER_FILLING_FOK # Default
        
        # Check supported filling modes
        if symbol_info.filling_mode == 0:
            filling_type = mt5.ORDER_FILLING_FOK
        elif (symbol_info.filling_mode & 2) != 0: # Check bit 2 (IOC)
            filling_type = mt5.ORDER_FILLING_IOC
        elif (symbol_info.filling_mode & 1) != 0: # Check bit 1 (FOK)
            filling_type = mt5.ORDER_FILLING_FOK
            
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": lot,
            "type": mt5.ORDER_TYPE_BUY if direction == 1 else mt5.ORDER_TYPE_SELL,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": 20,
            "magic": 232323,
            "comment": "Antigravity Portfolio",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": filling_type,
        }
        
        result = mt5.order_send(request)
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"Order failed: {result.comment}")
            return False
            
        logger.info(f"Trade executed: {symbol} #{result.order}")
        self.exposure_manager.register_trade(symbol, 0.01)
        return True

    def sync_positions(self):
        """Sync open positions to exposure manager"""
        if not self.mt5_client.is_connected: return
        
        positions = mt5.positions_get()
        pos_list = []
        if positions:
            for p in positions:
                pos_list.append(p._asdict())
        
        self.exposure_manager.sync_from_mt5(pos_list)

    def run_cycle(self):
        """Run one execution cycle logic"""
        logger.info("Starting execution cycle...")

        # 0. Check if rebalancing is needed
        if self._check_rebalance_needed():
            logger.info("Rebalancing triggered, executing rebalancing cycle...")
            self.rebalance_portfolio(trigger=RebalanceTrigger.SCHEDULED)

        # 1. Sync Exposure
        self.sync_positions()

        # 2. Iterate Strategies
        for symbol in self.symbols:
            # Enforce One Position Per Pair Rule
            positions = mt5.positions_get(symbol=symbol)
            if positions and len(positions) > 0:
                continue
                
            strategy = self.strategies[symbol]
            
            # Fetch Data
            # increased count for indicator warmup
            df = self.mt5_client.get_price_data(symbol, timeframe="H1", count=500) 
            if df is None:
                logger.warning(f"No data for {symbol}")
                continue
                
            # Calculate Indicators
            strategy.calculate_indicators(df)
            
            # Check Signal (at last closed candle = -2 index in 0-based indexing if including current open)
            # Actually get_price_data returns history. -1 is the last bar.
            # Usually we trade on Close of bar. So we look at -1 (completed bar) or -2?
            # get_price_data usually ends with the latest available bar. 
            # If start_pos=0, it includes incomplete current bar?
            # MT5 copy_rates_from_pos(0, ...) gets from current time back.
            # So df.iloc[-1] is current open bar. df.iloc[-2] is last closed bar.
            signal = strategy.get_signal(len(df) - 2)
            
            if signal != 0:
                direction_str = "BUY" if signal == 1 else "SELL"
                logger.info(f"SIGNAL detected for {symbol}: {direction_str}")
                
                # Check Risk
                if self.exposure_manager.check_trade_allowed(symbol, risk_percent=0.01):
                    # Execute
                    # Get ATR for SL
                    atr_val = strategy.atr[len(df)-2]
                    sl_pips = (atr_val * strategy.atr_mult) / mt5.symbol_info(symbol).point / 10
                    
                    self.execute_trade(symbol, signal, sl_pips)
                else:
                    logger.info(f"Signal ignored due to risk limits: {symbol}")
            
    def run(self):
        """Main Loop"""
        if not self.connect():
            return
            
        if self.live_mode:
            info = mt5.terminal_info()
            if not info.trade_allowed:
                logger.critical("🛑 CRITICAL: 'Algo Trading' is DISABLED in MT5 Terminal!")
                logger.critical("   Please click the 'Algo Trading' button in MT5 toolbar (Green Play Button).")
                logger.critical("   Exiting execution to prevent trade failures.")
                return
                
        try:
            while True:
                self.run_cycle()
                
                # Sleep for 1 minute (or align to candle close)
                logger.info("Cycle complete. Sleeping 60s...")
                time.sleep(60)
                
        except KeyboardInterrupt:
            logger.info("Stopping executor...")
        finally:
            self.mt5_client.disconnect()

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_dir / "portfolio_executor.log"),
            logging.StreamHandler()
        ]
    )

    parser = argparse.ArgumentParser(description="Multi-Strategy Portfolio Executor")
    parser.add_argument("--config", required=True, help="Path to portfolio config JSON")
    parser.add_argument("--live", action="store_true", help="Enable live trading (sends orders)")
    parser.add_argument("--enable-rebalancing", action="store_true", help="Enable automated portfolio rebalancing")
    args = parser.parse_args()

    executor = PortfolioExecutor(args.config, args.live, args.enable_rebalancing)
    executor.run()
