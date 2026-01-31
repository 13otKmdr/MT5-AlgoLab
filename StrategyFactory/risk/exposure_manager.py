"""
Currency Exposure Manager
Enforces maximum risk limits per currency
"""
import logging
from typing import Dict, List, Tuple, Optional

logger = logging.getLogger(__name__)

class ExposureManager:
    """
    Tracks and limits currency exposure.
    Rule: Max X% risk per currency across all open trades.
    """
    
    def __init__(self, max_risk_per_currency: float = 0.02):
        """
        Args:
            max_risk_per_currency: Max risk (0.02 = 2%) allowed per currency
        """
        self.max_currency_risk = max_risk_per_currency
        self.current_exposure = {} # Currency -> Total Risk %
        self.open_trades = {} # Ticket -> {s: symbol, r: risk}
        
    def reset(self):
        """Reset all exposures (e.g. before syncing from MT5)"""
        self.current_exposure = {}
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
            self.open_trades[pos['ticket']] = {'s': symbol, 'r': risk}
            
        logger.info(f"Exposure synced. Current: {self.current_exposure}")
        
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

    def check_trade_allowed(self, symbol: str, risk_percent: float = 0.01) -> bool:
        """
        Check if a new trade allowed
        
        Args:
            symbol: Pair symbol (e.g. "EURUSD")
            risk_percent: Planned risk (0.01 = 1%)
            
        Returns:
            True if trade is allowed
        """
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
        
    def register_trade(self, symbol: str, risk_percent: float = 0.01):
        """Register a new trade (after execution)"""
        self._add_exposure(symbol, risk_percent)
        
    def _add_exposure(self, symbol: str, risk: float):
        """Update internal exposure maps"""
        base, quote = self._parse_symbol(symbol)
        self.current_exposure[base] = self.current_exposure.get(base, 0.0) + risk
        if quote:
            self.current_exposure[quote] = self.current_exposure.get(quote, 0.0) + risk
