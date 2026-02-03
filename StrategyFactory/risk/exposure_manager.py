"""
Currency Exposure Manager
Enforces maximum risk limits per currency and per strategy
"""
import logging
from typing import Dict, List, Tuple, Optional

logger = logging.getLogger(__name__)

class ExposureManager:
    """
    Tracks and limits currency exposure and strategy-level risk.
    Rules:
    - Max X% risk per currency across all open trades
    - Tracks risk allocation per strategy for rebalancing decisions
    """

    def __init__(self, max_risk_per_currency: float = 0.02, max_risk_per_strategy: float = 0.10):
        """
        Args:
            max_risk_per_currency: Max risk (0.02 = 2%) allowed per currency
            max_risk_per_strategy: Max risk (0.10 = 10%) allowed per strategy
        """
        self.max_currency_risk = max_risk_per_currency
        self.max_strategy_risk = max_risk_per_strategy
        self.current_exposure = {} # Currency -> Total Risk %
        self.strategy_risk = {} # Strategy/Symbol -> Total Risk %
        self.open_trades = {} # Ticket -> {s: symbol, r: risk, strat: strategy}
        
    def reset(self):
        """Reset all exposures (e.g. before syncing from MT5)"""
        self.current_exposure = {}
        self.strategy_risk = {}
        self.open_trades = {}
        
    def sync_from_mt5(self, positions: List[dict]):
        """
        Sync exposure state from actual MT5 positions
        Args:
            positions: List of MT5 position dicts
        """
        self.reset()
        for pos in positions:
            symbol = pos['symbol']
            # Estimate risk if not available?
            # Ideally we know the risk % from comment or magic,
            # but for safety let's assume 1.0% per existing trade if unknown
            risk = 0.01
            self._add_exposure(symbol, risk)
            self.strategy_risk[symbol] = self.strategy_risk.get(symbol, 0.0) + risk
            self.open_trades[pos['ticket']] = {'s': symbol, 'r': risk, 'strat': symbol}

        logger.info(f"Exposure synced. Currency: {self.current_exposure}, Strategy: {self.strategy_risk}")
        
    def _parse_symbol(self, symbol: str) -> Tuple[str, Optional[str]]:
        """
        Parses symbol into Base and Quote currency.
        Handles standard 6-char pairs, indices, commodities, and suffixes.
        """
        # 1. Clean up suffixes (simplistic approach: split by first non-alphanumeric or dot/underscore)
        # Assuming standard suffixes start with . or _
        clean_sym = symbol
        for sep in ['.', '_']:
            if sep in clean_sym:
                clean_sym = clean_sym.split(sep)[0]
                break

        # 2. Standard Forex (6 chars)
        if len(clean_sym) == 6:
            return clean_sym[:3], clean_sym[3:]

        # 3. Check for standard Quote currencies at end
        # Order matters: longer quotes first if any overlap (e.g. USDT vs USD)
        quotes = ["USDT", "USDC", "BUSD", "USD", "EUR", "JPY", "GBP", "AUD", "CAD", "CHF", "NZD", "SGD", "HKD"]
        for q in quotes:
            if clean_sym.endswith(q) and len(clean_sym) > len(q):
                return clean_sym[:-len(q)], q

        # 4. Fallback: Treat entire symbol as Base, None as Quote
        # This handles indices (US30), commodities (GOLD), etc.
        return clean_sym, None

    def check_trade_allowed(self, symbol: str, risk_percent: float = 0.01, strategy: Optional[str] = None) -> bool:
        """
        Check if a new trade allowed

        Args:
            symbol: Pair symbol (e.g. "EURUSD")
            risk_percent: Planned risk (0.01 = 1%)
            strategy: Strategy name (defaults to symbol if not provided)

        Returns:
            True if trade is allowed
        """
        # Use symbol as strategy identifier if not provided
        if strategy is None:
            strategy = symbol

        # Check strategy-level risk limit
        strategy_exp = self.strategy_risk.get(strategy, 0.0)
        if strategy_exp + risk_percent > self.max_strategy_risk:
            logger.warning(f"Trade Blocked: {strategy} would exceed strategy limit ({strategy_exp:.1%}+{risk_percent:.1%} > {self.max_strategy_risk:.1%})")
            return False

        # Check currency-level risk limits
        base, quote = self._parse_symbol(symbol)

        base_exp = self.current_exposure.get(base, 0.0)

        if base_exp + risk_percent > self.max_currency_risk:
            logger.warning(f"Trade Blocked: {symbol} would exceed {base} limit ({base_exp:.1%}+{risk_percent:.1%} > {self.max_currency_risk:.1%})")
            return False

        if quote:
            quote_exp = self.current_exposure.get(quote, 0.0)
            if quote_exp + risk_percent > self.max_currency_risk:
                logger.warning(f"Trade Blocked: {symbol} would exceed {quote} limit ({quote_exp:.1%}+{risk_percent:.1%} > {self.max_currency_risk:.1%})")
                return False

        return True
        
    def register_trade(self, symbol: str, risk_percent: float = 0.01, strategy: Optional[str] = None, ticket: Optional[int] = None):
        """
        Register a new trade (after execution)

        Args:
            symbol: Pair symbol
            risk_percent: Risk percentage
            strategy: Strategy name (defaults to symbol if not provided)
            ticket: Optional MT5 ticket number
        """
        # Use symbol as strategy identifier if not provided
        if strategy is None:
            strategy = symbol

        self._add_exposure(symbol, risk_percent)
        self.strategy_risk[strategy] = self.strategy_risk.get(strategy, 0.0) + risk_percent

        if ticket is not None:
            self.open_trades[ticket] = {'s': symbol, 'r': risk_percent, 'strat': strategy}
        
    def _add_exposure(self, symbol: str, risk: float):
        """Update internal exposure maps"""
        base, quote = self._parse_symbol(symbol)
        self.current_exposure[base] = self.current_exposure.get(base, 0.0) + risk
        if quote:
            self.current_exposure[quote] = self.current_exposure.get(quote, 0.0) + risk

    def get_strategy_risk(self, strategy: str) -> float:
        """
        Get current risk percentage for a specific strategy

        Args:
            strategy: Strategy name/symbol

        Returns:
            Current risk as decimal (e.g., 0.02 for 2%)
        """
        return self.strategy_risk.get(strategy, 0.0)

    def get_all_strategy_risk(self) -> Dict[str, float]:
        """
        Get all strategy risks

        Returns:
            Dict mapping strategy name to current risk percentage
        """
        return self.strategy_risk.copy()

    def check_strategy_risk_allowed(self, strategy: str, risk_percent: float) -> bool:
        """
        Check if a strategy can accept additional risk

        Args:
            strategy: Strategy name/symbol
            risk_percent: Additional risk to add

        Returns:
            True if within strategy risk limits
        """
        current = self.strategy_risk.get(strategy, 0.0)
        return current + risk_percent <= self.max_strategy_risk

    def remove_trade(self, ticket: int) -> Optional[dict]:
        """
        Remove a trade from exposure tracking (e.g., after closing)

        Args:
            ticket: MT5 ticket number

        Returns:
            Trade dict if found, None otherwise
        """
        if ticket not in self.open_trades:
            logger.warning(f"Ticket {ticket} not found in open trades")
            return None

        trade = self.open_trades[ticket]
        symbol = trade['s']
        risk = trade['r']
        strategy = trade.get('strat', symbol)

        # Remove currency exposure
        base, quote = self._parse_symbol(symbol)
        self.current_exposure[base] = max(0.0, self.current_exposure.get(base, 0.0) - risk)
        if quote:
            self.current_exposure[quote] = max(0.0, self.current_exposure.get(quote, 0.0) - risk)

        # Remove strategy exposure
        self.strategy_risk[strategy] = max(0.0, self.strategy_risk.get(strategy, 0.0) - risk)

        # Remove from open trades
        del self.open_trades[ticket]

        logger.info(f"Removed trade {ticket}: {symbol} ({risk:.1%} risk)")
        return trade

    def get_strategy_allocation(self) -> Dict[str, float]:
        """
        Get current allocation percentages for all strategies

        Returns:
            Dict mapping strategy name to allocation percentage
        """
        return self.strategy_risk.copy()
