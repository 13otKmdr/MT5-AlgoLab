"""
Symbol Configuration Utility
Handles environment-based symbol suffix for Local vs FTMO VPS.

Usage:
    from execution.symbol_config import get_symbol, get_symbols

    # Single symbol
    symbol = get_symbol("BTCF26")  # Returns "BTCF26" (local) or "BTCF26.sim" (FTMO VPS)

    # List of symbols
    symbols = get_symbols(["EURUSD", "GBPUSD"])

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


if __name__ == "__main__":
    # Test current configuration
    print(f"Current environment: {get_current_env_name()}")
    print(f"Symbol suffix: '{get_symbol_suffix()}'")
    print()
    print("Symbol transformations:")
    test_symbols = ["EURUSD", "GBPUSD", "BTCF26", "XAUG26", "US500H26"]
    for sym in test_symbols:
        print(f"  {sym} -> {get_symbol(sym)}")
    print()
    print("To switch environments, run:")
    print("  python execution/switch_environment.py --env local      # No suffix")
    print("  python execution/switch_environment.py --env ftmo_vps   # .sim suffix")
