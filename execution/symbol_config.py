"""
Symbol Configuration Utility
Handles environment-based symbol suffix for Local vs FTMO VPS.
Integrates with SymbolNormalizer for canonical symbol mapping.

Usage:
    from execution.symbol_config import get_symbol, get_symbols, get_canonical_symbol

    # Single symbol (with environment suffix)
    symbol = get_symbol("BTCF26")  # Returns "BTCF26" (local) or "BTCF26.sim" (FTMO VPS)

    # List of symbols
    symbols = get_symbols(["EURUSD", "GBPUSD"])

    # Convert broker-specific to canonical
    canonical = get_canonical_symbol("EURUSD.sim")  # Returns "EURUSD"
    canonical = get_canonical_symbol("BTCF26")      # Returns "BTCUSD"

    # Check current environment
    from execution.symbol_config import get_current_env_name
    print(get_current_env_name())  # "local" or "ftmo_vps"

To switch environments, use:
    python execution/switch_environment.py --env local      # No suffix
    python execution/switch_environment.py --env ftmo_vps   # .sim suffix
"""
import json
import os
from pathlib import Path
from typing import List, Optional

# Import SymbolNormalizer for canonical symbol mapping
try:
    from DiscoveryEngine.bridge.symbol_normalizer import get_normalizer
    _NORMALIZER_AVAILABLE = True
except ImportError:
    _NORMALIZER_AVAILABLE = False

# Config file path
_CONFIG_PATH = Path(__file__).parent / "env_config.json"
_cached_config: Optional[dict] = None


def _load_config() -> dict:
    """Load environment configuration from file (with caching)."""
    global _cached_config

    if _cached_config is not None:
        return _cached_config

    if _CONFIG_PATH.exists():
        with open(_CONFIG_PATH, "r") as f:
            _cached_config = json.load(f)
            return _cached_config

    # Fallback to environment variable for backwards compatibility
    env = os.environ.get("FTMO_ENV", "development")
    if env == "production":
        return {"current_environment": "ftmo_vps", "environments": {"ftmo_vps": {"symbol_suffix": ".sim"}}}
    return {"current_environment": "local", "environments": {"local": {"symbol_suffix": ""}}}


def clear_config_cache() -> None:
    """Clear cached config (useful after switching environments)."""
    global _cached_config
    _cached_config = None


def get_current_env_name() -> str:
    """Get the name of the current environment."""
    config = _load_config()
    return config.get("current_environment", "local")


def get_symbol_suffix() -> str:
    """
    Get symbol suffix based on current environment.

    - local: no suffix (e.g., EURUSD)
    - ftmo_vps: .sim suffix (e.g., EURUSD.sim)

    To switch environments:
        python execution/switch_environment.py --env local
        python execution/switch_environment.py --env ftmo_vps
    """
    config = _load_config()
    current_env = config.get("current_environment", "local")
    environments = config.get("environments", {})
    env_settings = environments.get(current_env, {})
    return env_settings.get("symbol_suffix", "")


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


def get_canonical_symbol(symbol: str) -> str:
    """
    Convert broker-specific symbol to canonical name.

    Uses the SymbolNormalizer to map broker-specific symbols (EURUSD.sim,
    EURUSDm, BTCF26, etc.) to their canonical names (EURUSD, BTCUSD, etc.).

    Args:
        symbol: Broker-specific or canonical symbol

    Returns:
        Canonical symbol name. Returns original symbol if normalizer unavailable
        or no mapping found.

    Examples:
        >>> get_canonical_symbol("EURUSD.sim")
        'EURUSD'
        >>> get_canonical_symbol("BTCF26")
        'BTCUSD'
        >>> get_canonical_symbol("EURUSD")  # Already canonical
        'EURUSD'
    """
    if not _NORMALIZER_AVAILABLE:
        # Fallback: simple .sim removal if normalizer not available
        if symbol.endswith(".sim"):
            return symbol.replace(".sim", "")
        return symbol

    try:
        normalizer = get_normalizer()
        return normalizer.to_canonical(symbol)
    except Exception:
        # Fallback to simple logic if normalizer fails
        if symbol.endswith(".sim"):
            return symbol.replace(".sim", "")
        return symbol


def get_broker_symbol(canonical: str, broker_id: Optional[str] = None) -> str:
    """
    Convert canonical symbol to broker-specific name.

    Args:
        canonical: Canonical symbol name (e.g., "EURUSD", "BTCUSD")
        broker_id: Optional broker ID (e.g., "ftmo", "fxpro", "futures").
                   If None, uses current environment to determine broker.

    Returns:
        Broker-specific symbol. Returns canonical symbol if normalizer unavailable
        or no mapping found.

    Examples:
        >>> get_broker_symbol("EURUSD", broker_id="ftmo")
        'EURUSD.sim'
        >>> get_broker_symbol("BTCUSD", broker_id="futures")
        'BTCF26'
    """
    if not _NORMALIZER_AVAILABLE:
        # Fallback: use environment suffix if normalizer not available
        if broker_id is None and get_symbol_suffix():
            return f"{canonical}{get_symbol_suffix()}"
        return canonical

    try:
        # Determine broker ID from environment if not provided
        if broker_id is None:
            current_env = get_current_env_name()
            broker_id = "ftmo" if current_env == "ftmo_vps" else "icmarkets"

        normalizer = get_normalizer()
        return normalizer.to_broker(canonical, broker_id)
    except Exception:
        # Fallback to environment suffix if normalizer fails
        suffix = get_symbol_suffix()
        if suffix and not canonical.endswith(suffix):
            return f"{canonical}{suffix}"
        return canonical


def get_canonical_symbols(symbols: List[str]) -> List[str]:
    """
    Convert list of broker-specific symbols to canonical names.

    Args:
        symbols: List of broker-specific or canonical symbols

    Returns:
        List of canonical symbol names
    """
    return [get_canonical_symbol(s) for s in symbols]


if __name__ == "__main__":
    # Test current configuration
    print(f"Current environment: {get_current_env_name()}")
    print(f"Symbol suffix: '{get_symbol_suffix()}'")
    print()

    # Test environment-based suffix
    print("Symbol transformations (environment-based):")
    test_symbols = ["EURUSD", "GBPUSD", "BTCF26", "XAUG26", "US500H26"]
    for sym in test_symbols:
        print(f"  {sym} -> {get_symbol(sym)}")
    print()

    # Test canonical symbol conversion
    print("Canonical symbol conversions:")
    broker_symbols = ["EURUSD.sim", "EURUSDm", "BTCF26", "XAUG26", "EUR_USD"]
    for sym in broker_symbols:
        canonical = get_canonical_symbol(sym)
        print(f"  {sym:15} -> {canonical}")
    print()

    # Test broker symbol conversion
    if _NORMALIZER_AVAILABLE:
        print("Broker symbol conversions:")
        canonical_symbols = ["EURUSD", "GBPUSD", "BTCUSD"]
        for canonical in canonical_symbols:
            ftmo_sym = get_broker_symbol(canonical, broker_id="ftmo")
            fxpro_sym = get_broker_symbol(canonical, broker_id="fxpro")
            futures_sym = get_broker_symbol(canonical, broker_id="futures")
            print(f"  {canonical:10} -> FTMO: {ftmo_sym:15} FXPro: {fxpro_sym:15} Futures: {futures_sym}")
        print()

    print("To switch environments, run:")
    print("  python execution/switch_environment.py --env local      # No suffix")
    print("  python execution/switch_environment.py --env ftmo_vps   # .sim suffix")
