"""
Exposure Manager
Tracks currency exposure across multiple strategies to enforce risk limits.
"""
from typing import Dict, List
from collections import defaultdict


class ExposureManager:
    """Manages currency exposure limits across portfolio"""
    
    def __init__(self, max_currency_risk_pct: float = 2.0):
        """
        Args:
            max_currency_risk_pct: Maximum risk per currency as % of balance
        """
        self.max_currency_risk_pct = max_currency_risk_pct
        self.current_exposure = defaultdict(float)  # {currency: risk_pct}
        
    def get_currencies(self, symbol: str) -> tuple:
        """Extract base and quote currencies from symbol"""
        # Assumes standard 6-char format (e.g. EURUSD, GBPJPY)
        if len(symbol) >= 6:
            return symbol[:3], symbol[3:6]
        return None, None
    
    def check_trade(self, symbol: str, risk_pct: float) -> bool:
        """
        Check if a new trade would violate exposure limits
        
        Args:
            symbol: Trading pair (e.g. 'EURGBP')
            risk_pct: Risk % for this trade
            
        Returns:
            True if trade is allowed, False otherwise
        """
        base, quote = self.get_currencies(symbol)
        if not base or not quote:
            return False
            
        # Check if adding this trade would exceed limits
        new_base_exposure = self.current_exposure[base] + risk_pct
        new_quote_exposure = self.current_exposure[quote] + risk_pct
        
        if new_base_exposure > self.max_currency_risk_pct:
            return False
        if new_quote_exposure > self.max_currency_risk_pct:
            return False
            
        return True
    
    def add_position(self, symbol: str, risk_pct: float):
        """Add a position to exposure tracking"""
        base, quote = self.get_currencies(symbol)
        if base and quote:
            self.current_exposure[base] += risk_pct
            self.current_exposure[quote] += risk_pct
    
    def remove_position(self, symbol: str, risk_pct: float):
        """Remove a position from exposure tracking"""
        base, quote = self.get_currencies(symbol)
        if base and quote:
            self.current_exposure[base] = max(0, self.current_exposure[base] - risk_pct)
            self.current_exposure[quote] = max(0, self.current_exposure[quote] - risk_pct)
    
    def get_exposure_report(self) -> Dict[str, float]:
        """Get current exposure by currency"""
        return dict(self.current_exposure)
    
    def reset(self):
        """Reset all exposure tracking"""
        self.current_exposure.clear()
