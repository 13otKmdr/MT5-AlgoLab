"""
Instrument Scoring Engine
Ranks FTMO instruments by tradability metrics for algorithmic trading.
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional
import numpy as np

try:
    import MetaTrader5 as mt5
except ImportError:
    print("❌ MetaTrader5 package not installed")
    sys.exit(1)

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
OUTPUT_DIR = PROJECT_ROOT / "output" / "instrument_scores"


def load_config(filename: str) -> dict:
    """Load a configuration file."""
    with open(CONFIG_DIR / filename, "r") as f:
        return json.load(f)


def load_scanned_symbols() -> dict:
    """Load previously scanned symbols."""
    scan_path = OUTPUT_DIR / "scanned_symbols.json"
    if not scan_path.exists():
        print("❌ No scanned symbols found. Run scan_ftmo_symbols.py first.")
        sys.exit(1)
    
    with open(scan_path, "r") as f:
        return json.load(f)


def calculate_volatility(symbol: str, timeframe: int = mt5.TIMEFRAME_H1, bars: int = 500) -> float:
    """Calculate ATR-based volatility score (0-100)."""
    rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, bars)
    if rates is None or len(rates) < 14:
        return 0.0
    
    # Calculate ATR manually
    highs = np.array([r['high'] for r in rates])
    lows = np.array([r['low'] for r in rates])
    closes = np.array([r['close'] for r in rates])
    
    tr1 = highs[1:] - lows[1:]
    tr2 = np.abs(highs[1:] - closes[:-1])
    tr3 = np.abs(lows[1:] - closes[:-1])
    
    tr = np.maximum(np.maximum(tr1, tr2), tr3)
    atr = np.mean(tr[-14:])
    
    # Normalize: ATR as % of price
    avg_price = np.mean(closes[-14:])
    atr_pct = (atr / avg_price) * 100 if avg_price > 0 else 0
    
    # Score: higher volatility = higher score (capped at 5% ATR)
    score = min(atr_pct / 5.0 * 100, 100)
    return round(score, 2)


def calculate_liquidity_score(symbol: str, bars: int = 500) -> float:
    """Calculate liquidity score based on tick volume consistency."""
    rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, bars)
    if rates is None or len(rates) < 50:
        return 0.0
    
    volumes = np.array([r['tick_volume'] for r in rates])
    
    # Higher avg volume + lower variance = better liquidity
    avg_volume = np.mean(volumes)
    std_volume = np.std(volumes)
    cv = std_volume / avg_volume if avg_volume > 0 else float('inf')
    
    # Inverse CV normalized (lower CV = higher score)
    score = max(0, 100 - cv * 50)
    return round(score, 2)


def calculate_session_overlap_score(symbol: str) -> float:
    """Score based on trading hours flexibility."""
    info = mt5.symbol_info(symbol)
    if info is None:
        return 0.0
    
    # Check if symbol trades in multiple sessions
    # Major forex pairs get high score (24/5 trading)
    symbol_upper = symbol.upper()
    
    # Major currency pairs (24h trading, high overlap)
    majors = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"]
    if any(m in symbol_upper for m in majors):
        return 100.0
    
    # Minor pairs (good overlap)
    minors = ["EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD"]
    minor_count = sum(1 for m in minors if m in symbol_upper)
    if minor_count >= 2:
        return 85.0
    
    # Indices (limited hours)
    if "US30" in symbol_upper or "US100" in symbol_upper or "US500" in symbol_upper:
        return 70.0
    
    # Commodities (varies)
    if "XAU" in symbol_upper or "XAG" in symbol_upper:
        return 75.0
    
    # Exotics (limited liquidity windows)
    return 50.0


def calculate_correlation_diversity(symbol: str, existing_symbols: list) -> float:
    """Score based on correlation to existing portfolio (lower correlation = higher score)."""
    if not existing_symbols:
        return 100.0  # First symbol gets max diversity score
    
    # Get price data for correlation
    current_rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 200)
    if current_rates is None or len(current_rates) < 50:
        return 50.0  # Neutral score if can't calculate
    
    current_returns = np.diff([r['close'] for r in current_rates])
    
    correlations = []
    for existing in existing_symbols[:10]:  # Limit comparison to top 10
        existing_rates = mt5.copy_rates_from_pos(existing, mt5.TIMEFRAME_H1, 0, 200)
        if existing_rates is None or len(existing_rates) < 50:
            continue
        
        existing_returns = np.diff([r['close'] for r in existing_rates])
        
        # Align lengths
        min_len = min(len(current_returns), len(existing_returns))
        if min_len < 30:
            continue
        
        corr = np.corrcoef(current_returns[-min_len:], existing_returns[-min_len:])[0, 1]
        correlations.append(abs(corr))
    
    if not correlations:
        return 75.0
    
    avg_corr = np.mean(correlations)
    # Lower correlation = higher score
    score = (1 - avg_corr) * 100
    return round(max(0, min(100, score)), 2)


def score_instrument(symbol_data: dict, weights: dict, ranked_symbols: list) -> dict:
    """Calculate composite score for an instrument."""
    symbol = symbol_data["symbol"]
    
    # Enable symbol in Market Watch
    mt5.symbol_select(symbol, True)
    
    # Calculate component scores
    spread_score = max(0, 100 - symbol_data["spread_pips"] * 10)  # Lower spread = higher score
    volatility_score = calculate_volatility(symbol)
    liquidity_score = calculate_liquidity_score(symbol)
    session_score = calculate_session_overlap_score(symbol)
    diversity_score = calculate_correlation_diversity(symbol, ranked_symbols)
    
    # Apply weights
    composite = (
        spread_score * weights.get("spread_weight", 0.30) +
        volatility_score * weights.get("volatility_weight", 0.25) +
        liquidity_score * weights.get("liquidity_weight", 0.20) +
        session_score * weights.get("session_overlap_weight", 0.15) +
        diversity_score * weights.get("correlation_weight", 0.10)
    )
    
    return {
        "symbol": symbol,
        "category": symbol_data["category"],
        "composite_score": round(composite, 2),
        "components": {
            "spread_score": round(spread_score, 2),
            "volatility_score": volatility_score,
            "liquidity_score": liquidity_score,
            "session_score": session_score,
            "diversity_score": diversity_score
        },
        "metadata": {
            "spread_pips": symbol_data["spread_pips"],
            "contract_size": symbol_data["contract_size"],
            "min_lot": symbol_data["min_lot"]
        }
    }


def score_all_instruments() -> dict:
    """Score all scanned instruments."""
    print("\n" + "=" * 60)
    print("📊 Instrument Scoring Engine")
    print("=" * 60)
    
    # Initialize MT5
    if not mt5.initialize():
        print(f"❌ Failed to initialize MT5: {mt5.last_error()}")
        return {"error": "MT5 initialization failed"}
    
    # Load data
    scanned = load_scanned_symbols()
    config = load_config("optimization_params.json")
    weights = config.get("instrument_scoring", {})
    
    results = {
        "scoring_timestamp": datetime.now().isoformat(),
        "weights_used": weights,
        "rankings": [],
        "by_category": {}
    }
    
    ranked_symbols = []
    
    # Process each category
    for category, data in scanned.get("categories", {}).items():
        print(f"\n📈 Scoring {category}...")
        
        category_scores = []
        for symbol_data in data.get("found", []):
            try:
                score = score_instrument(symbol_data, weights, ranked_symbols)
                category_scores.append(score)
                ranked_symbols.append(symbol_data["symbol"])
                print(f"  {symbol_data['symbol']}: {score['composite_score']:.1f}")
            except Exception as e:
                print(f"  ⚠️ {symbol_data['symbol']}: Error - {e}")
        
        # Sort category by score
        category_scores.sort(key=lambda x: x["composite_score"], reverse=True)
        results["by_category"][category] = category_scores
        results["rankings"].extend(category_scores)
    
    # Sort overall rankings
    results["rankings"].sort(key=lambda x: x["composite_score"], reverse=True)
    
    # Add rank numbers
    for i, item in enumerate(results["rankings"], 1):
        item["rank"] = i
    
    # Summary
    print("\n" + "=" * 60)
    print("🏆 Top 10 Instruments")
    print("=" * 60)
    for item in results["rankings"][:10]:
        print(f"  #{item['rank']:2d} {item['symbol']:12s} Score: {item['composite_score']:.1f} ({item['category']})")
    
    # Save results
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / "ranking.json"
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\n💾 Rankings saved to: {output_path}")
    
    mt5.shutdown()
    return results


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Score FTMO instruments by tradability")
    parser.add_argument("--top", type=int, default=10, help="Number of top instruments to display")
    args = parser.parse_args()
    
    results = score_all_instruments()
    
    if results.get("error"):
        sys.exit(1)


if __name__ == "__main__":
    main()
