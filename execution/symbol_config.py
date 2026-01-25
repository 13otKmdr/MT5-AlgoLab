"""
Symbol Configuration Utility
Handles environment-based symbol suffix for R&D vs FTMO production.

Usage:
    from execution.symbol_config import get_symbol, get_symbols
    
    # Single symbol
    symbol = get_symbol("BTCF26")  # Returns "BTCF26" (R&D) or "BTCF26.sim" (prod)
    
    # List of symbols
    symbols = get_symbols(["EURUSD", "GBPUSD"])
"""
import os
from typing import List


def get_symbol_suffix() -> str:
    """
    Get symbol suffix based on environment.
    
    Set FTMO_ENV=production on VPS to use .sim suffix.
    Default (R&D): no suffix
    """
    env = os.environ.get("FTMO_ENV", "development")
    if env == "production":
        return ".sim"
    return ""


def get_symbol(base_symbol: str) -> str:
    """Get full symbol with environment-appropriate suffix."""
    suffix = get_symbol_suffix()
    # Don't double-add suffix
    if base_symbol.endswith(".sim"):
        return base_symbol if suffix else base_symbol.replace(".sim", "")
    return f"{base_symbol}{suffix}"


def get_symbols(base_symbols: List[str]) -> List[str]:
    """Get list of symbols with environment-appropriate suffix."""
    return [get_symbol(s) for s in base_symbols]


def apply_suffix_to_config(config: dict) -> dict:
    """
    Apply environment suffix to config symbol list.
    Modifies config in-place and returns it.
    """
    if "symbol_settings" in config and "symbols" in config["symbol_settings"]:
        config["symbol_settings"]["symbols"] = get_symbols(
            config["symbol_settings"]["symbols"]
        )
    return config


if __name__ == "__main__":
    # Test
    print(f"Current environment: {os.environ.get('FTMO_ENV', 'development')}")
    print(f"Symbol suffix: '{get_symbol_suffix()}'")
    print(f"BTCF26 -> {get_symbol('BTCF26')}")
    print(f"EURUSD -> {get_symbol('EURUSD')}")
