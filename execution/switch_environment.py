"""
Environment Switching Workflow
Switches symbol configuration between Local (no suffix) and FTMO VPS (.sim suffix).

Usage:
    # Show current environment
    python execution/switch_environment.py --status

    # Switch to local (no suffix)
    python execution/switch_environment.py --env local

    # Switch to FTMO VPS (.sim suffix)
    python execution/switch_environment.py --env ftmo_vps

    # Interactive mode
    python execution/switch_environment.py

    # Verify symbols for current environment
    python execution/switch_environment.py --verify
"""
import argparse
import json
import os
import sys
from pathlib import Path
from typing import Optional

# Config file path
CONFIG_PATH = Path(__file__).parent / "env_config.json"


def load_config() -> dict:
    """Load environment configuration."""
    if not CONFIG_PATH.exists():
        # Create default config if missing
        default_config = {
            "current_environment": "local",
            "environments": {
                "local": {
                    "name": "Local Development",
                    "description": "Local MT5 instance without symbol suffix",
                    "symbol_suffix": "",
                    "mt5_terminal": "default"
                },
                "ftmo_vps": {
                    "name": "FTMO VPS",
                    "description": "FTMO MT5 instance with .sim suffix",
                    "symbol_suffix": ".sim",
                    "mt5_terminal": "FTMO"
                }
            }
        }
        save_config(default_config)
        return default_config

    with open(CONFIG_PATH, "r") as f:
        return json.load(f)


def save_config(config: dict) -> None:
    """Save environment configuration."""
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=4)


def get_current_environment() -> tuple[str, dict]:
    """Get current environment name and settings."""
    config = load_config()
    env_name = config["current_environment"]
    env_settings = config["environments"].get(env_name, {})
    return env_name, env_settings


def switch_environment(env_name: str) -> bool:
    """Switch to specified environment."""
    config = load_config()

    if env_name not in config["environments"]:
        print(f"Error: Unknown environment '{env_name}'")
        print(f"Available environments: {list(config['environments'].keys())}")
        return False

    old_env = config["current_environment"]
    config["current_environment"] = env_name
    save_config(config)

    new_settings = config["environments"][env_name]
    print(f"\n{'='*50}")
    print(f"Environment switched: {old_env} -> {env_name}")
    print(f"{'='*50}")
    print(f"Name: {new_settings['name']}")
    print(f"Description: {new_settings['description']}")
    print(f"Symbol suffix: '{new_settings['symbol_suffix']}' (empty = no suffix)")
    print(f"{'='*50}\n")

    # Show example symbols
    print("Example symbol transformations:")
    test_symbols = ["EURUSD", "BTCF26", "XAUG26", "US500H26"]
    suffix = new_settings["symbol_suffix"]
    for sym in test_symbols:
        print(f"  {sym} -> {sym}{suffix}")

    return True


def show_status() -> None:
    """Show current environment status."""
    env_name, env_settings = get_current_environment()
    config = load_config()

    print(f"\n{'='*50}")
    print("MT5 Environment Configuration")
    print(f"{'='*50}")
    print(f"\nCurrent Environment: {env_name}")
    print(f"  Name: {env_settings.get('name', 'N/A')}")
    print(f"  Description: {env_settings.get('description', 'N/A')}")
    print(f"  Symbol suffix: '{env_settings.get('symbol_suffix', '')}' (empty = no suffix)")

    print(f"\nAvailable Environments:")
    for name, settings in config["environments"].items():
        marker = " <-- ACTIVE" if name == env_name else ""
        suffix = settings.get("symbol_suffix", "")
        suffix_display = f"'{suffix}'" if suffix else "(none)"
        print(f"  - {name}: suffix={suffix_display}{marker}")
    print()


def verify_symbols() -> None:
    """Verify symbol configuration with MT5."""
    env_name, env_settings = get_current_environment()
    suffix = env_settings.get("symbol_suffix", "")

    print(f"\nVerifying symbols for environment: {env_name}")
    print(f"Symbol suffix: '{suffix}'\n")

    try:
        import MetaTrader5 as mt5

        if not mt5.initialize():
            print("Error: Failed to initialize MT5")
            print("Make sure MT5 terminal is running.")
            return

        # Test symbols
        test_symbols = ["EURUSD", "GBPUSD", "BTCF26"]

        print("Symbol Verification:")
        print("-" * 40)

        for base_sym in test_symbols:
            full_sym = f"{base_sym}{suffix}"
            info = mt5.symbol_info(full_sym)
            status = "OK" if info is not None else "NOT FOUND"
            print(f"  {full_sym}: {status}")

        mt5.shutdown()
        print("-" * 40)
        print("\nTip: If symbols are NOT FOUND, you may need to switch environments.")

    except ImportError:
        print("Warning: MetaTrader5 package not available.")
        print("Install with: pip install MetaTrader5")


def interactive_mode() -> None:
    """Run interactive environment selection."""
    config = load_config()

    print(f"\n{'='*50}")
    print("MT5 Environment Switcher - Interactive Mode")
    print(f"{'='*50}\n")

    print("Select target environment:\n")
    environments = list(config["environments"].items())
    current = config["current_environment"]

    for i, (name, settings) in enumerate(environments, 1):
        marker = " <-- CURRENT" if name == current else ""
        print(f"  [{i}] {settings['name']}{marker}")
        print(f"      Suffix: '{settings['symbol_suffix']}' | {settings['description']}")
        print()

    print("  [0] Cancel")
    print()

    try:
        choice = input("Enter choice (0-2): ").strip()

        if choice == "0":
            print("Cancelled.")
            return

        idx = int(choice) - 1
        if 0 <= idx < len(environments):
            env_name = environments[idx][0]
            switch_environment(env_name)
        else:
            print("Invalid choice.")
    except (ValueError, KeyboardInterrupt):
        print("\nCancelled.")


def main():
    parser = argparse.ArgumentParser(
        description="Switch MT5 symbol environment between Local and FTMO VPS",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python execution/switch_environment.py --status       # Show current config
    python execution/switch_environment.py --env local    # Switch to local (no suffix)
    python execution/switch_environment.py --env ftmo_vps # Switch to FTMO (.sim suffix)
    python execution/switch_environment.py --verify       # Verify MT5 symbols
    python execution/switch_environment.py                # Interactive mode
        """
    )

    parser.add_argument(
        "--env", "-e",
        choices=["local", "ftmo_vps"],
        help="Environment to switch to: 'local' (no suffix) or 'ftmo_vps' (.sim suffix)"
    )
    parser.add_argument(
        "--status", "-s",
        action="store_true",
        help="Show current environment status"
    )
    parser.add_argument(
        "--verify", "-v",
        action="store_true",
        help="Verify symbols exist in MT5 for current environment"
    )

    args = parser.parse_args()

    if args.status:
        show_status()
    elif args.verify:
        verify_symbols()
    elif args.env:
        switch_environment(args.env)
    else:
        # No args - interactive mode
        interactive_mode()


if __name__ == "__main__":
    main()
