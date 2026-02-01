"""
FTMO Symbol Scanner
Scans MT5 for all available symbols and matches against FTMO's allowed instrument list.
Outputs a validated symbol list with current spread/volatility data.
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import Optional

try:
    import MetaTrader5 as mt5
except ImportError:
    print("❌ MetaTrader5 package not installed")
    sys.exit(1)

# Add parent directory to path for lib imports
sys.path.insert(0, str(Path(__file__).parent.parent / "lib"))

try:
    from symbol_normalizer import SymbolNormalizer
except ImportError:
    print("⚠️  SymbolNormalizer not available, using fallback logic")
    SymbolNormalizer = None

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
OUTPUT_DIR = PROJECT_ROOT / "output" / "instrument_scores"
LIB_DIR = PROJECT_ROOT / "lib"


@dataclass
class SymbolData:
    """Container for symbol information."""
    symbol: str
    description: str
    category: str
    available: bool
    visible: bool
    spread_points: float
    spread_pips: float
    tick_size: float
    tick_value: float
    contract_size: float
    min_lot: float
    max_lot: float
    lot_step: float
    swap_long: float
    swap_short: float
    trade_mode: int
    digits: int
    point: float


def load_ftmo_instruments() -> dict:
    """Load FTMO instruments configuration."""
    config_path = CONFIG_DIR / "ftmo_instruments.json"
    with open(config_path, "r") as f:
        return json.load(f)


def get_symbol_normalizer() -> Optional[SymbolNormalizer]:
    """Initialize and return SymbolNormalizer instance."""
    if SymbolNormalizer is None:
        return None

    mapping_path = CONFIG_DIR / "broker_symbol_mapping.json"
    if not mapping_path.exists():
        return None

    try:
        return SymbolNormalizer(str(mapping_path))
    except Exception as e:
        print(f"⚠️  Failed to initialize SymbolNormalizer: {e}")
        return None


def get_symbol_variants(base_symbol: str, suffix: str = "", normalizer: Optional[SymbolNormalizer] = None) -> list:
    """Generate possible symbol name variants using SymbolNormalizer or fallback logic."""
    # Try SymbolNormalizer first (convert canonical to broker-specific)
    if normalizer:
        try:
            # Get broker-specific symbol for FTMO
            broker_symbol = normalizer.to_broker(base_symbol, broker="FTMO")
            if broker_symbol and broker_symbol != base_symbol:
                # Return both canonical and broker-specific variants
                return [base_symbol, broker_symbol]
        except Exception:
            pass  # Fall through to legacy logic

    # Fallback to legacy variant generation
    variants = [
        base_symbol,
        f"{base_symbol}{suffix}",
        base_symbol.replace("/", ""),
        f"{base_symbol.replace('/', '')}{suffix}",
    ]
    return list(set(variants))


def scan_symbol(symbol_name: str, category: str) -> Optional[SymbolData]:
    """Scan a single symbol and extract its data."""
    info = mt5.symbol_info(symbol_name)
    if info is None:
        return None
    
    # Calculate spread in pips
    spread_points = info.spread
    point = info.point
    digits = info.digits
    
    # For 5-digit pairs, 1 pip = 10 points; for 3-digit (JPY), 1 pip = 1 point
    pip_multiplier = 10 if digits == 5 or digits == 3 else 1
    spread_pips = spread_points / pip_multiplier if pip_multiplier > 0 else spread_points
    
    return SymbolData(
        symbol=info.name,
        description=info.description,
        category=category,
        available=True,
        visible=info.visible,
        spread_points=spread_points,
        spread_pips=round(spread_pips, 2),
        tick_size=info.trade_tick_size,
        tick_value=info.trade_tick_value,
        contract_size=info.trade_contract_size,
        min_lot=info.volume_min,
        max_lot=info.volume_max,
        lot_step=info.volume_step,
        swap_long=info.swap_long,
        swap_short=info.swap_short,
        trade_mode=info.trade_mode,
        digits=digits,
        point=point
    )


def scan_all_ftmo_symbols(dry_run: bool = False) -> dict:
    """Scan all FTMO-allowed symbols."""
    print("\n" + "=" * 60)
    print("🔍 FTMO Symbol Scanner")
    print("=" * 60)

    # Initialize MT5
    if not mt5.initialize():
        print(f"❌ Failed to initialize MT5: {mt5.last_error()}")
        return {"error": "MT5 initialization failed"}

    # Load FTMO instruments config
    ftmo_config = load_ftmo_instruments()
    suffix = ftmo_config.get("symbol_suffix", "")

    # Initialize SymbolNormalizer
    normalizer = get_symbol_normalizer()
    if normalizer:
        print("✅ Using centralized symbol mapping")
    else:
        print("⚠️  Using fallback symbol resolution")

    results = {
        "scan_timestamp": datetime.now().isoformat(),
        "suffix_used": suffix,
        "symbol_normalization": "enabled" if normalizer else "fallback",
        "categories": {},
        "summary": {
            "total_configured": 0,
            "total_found": 0,
            "total_missing": 0
        }
    }

    # Scan each category
    categories = ["forex_majors", "forex_minors", "forex_exotics", "indices", "commodities", "crypto"]

    for category in categories:
        if category not in ftmo_config:
            continue

        print(f"\n📊 Scanning {category.upper()}...")

        category_results = {
            "found": [],
            "missing": []
        }

        instruments = ftmo_config[category]
        for instrument in instruments:
            base_symbol = instrument["symbol"] if isinstance(instrument, dict) else instrument

            # Try variants (with and without suffix, using SymbolNormalizer if available)
            found = False
            for variant in get_symbol_variants(base_symbol, suffix, normalizer):
                symbol_data = scan_symbol(variant, category)
                if symbol_data:
                    category_results["found"].append(asdict(symbol_data))
                    print(f"  ✅ {variant} (spread: {symbol_data.spread_pips} pips)")
                    found = True
                    break

            if not found:
                category_results["missing"].append(base_symbol)
                print(f"  ❌ {base_symbol} - NOT FOUND")

            results["summary"]["total_configured"] += 1

        results["summary"]["total_found"] += len(category_results["found"])
        results["summary"]["total_missing"] += len(category_results["missing"])
        results["categories"][category] = category_results

    # Summary
    print("\n" + "=" * 60)
    print("📋 Scan Summary")
    print("=" * 60)
    print(f"  Total configured: {results['summary']['total_configured']}")
    print(f"  Found:            {results['summary']['total_found']}")
    print(f"  Missing:          {results['summary']['total_missing']}")

    # Save results
    if not dry_run:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        output_path = OUTPUT_DIR / "scanned_symbols.json"
        with open(output_path, "w") as f:
            json.dump(results, f, indent=2)
        print(f"\n💾 Results saved to: {output_path}")

    mt5.shutdown()
    return results


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Scan FTMO symbols from MT5")
    parser.add_argument("--dry-run", action="store_true", help="Run without saving output")
    parser.add_argument("--suffix", type=str, default="", help="Override symbol suffix (e.g., .sim)")
    args = parser.parse_args()
    
    results = scan_all_ftmo_symbols(dry_run=args.dry_run)
    
    if results.get("error"):
        sys.exit(1)
    
    # Return found count for validation
    return results["summary"]["total_found"]


if __name__ == "__main__":
    main()
