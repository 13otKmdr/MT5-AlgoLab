#!/usr/bin/env python3
"""
Summarize discovery results for spot_fx_tier3 and spot_fx_tier4.
"""

import json
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
DATABASE_DIR = PROJECT_ROOT / "DiscoveryEngine" / "database"
CANDIDATES_DIR = PROJECT_ROOT / "StrategyFactory" / "candidates"

def load_json(filepath):
    """Load JSON file safely."""
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading {filepath}: {e}")
        return None

def analyze_discovery_file(category, timeframe):
    """Analyze a discovery result file."""
    filepath = DATABASE_DIR / f"volume_analysis_{category}_{timeframe}.json"

    if not filepath.exists():
        return None

    data = load_json(filepath)
    if not data:
        return None

    # Check if file is empty
    if isinstance(data, list) and len(data) == 0:
        return {}

    results_by_symbol = {}

    # Data is a list of candidate objects
    if isinstance(data, list):
        for candidate in data:
            if not isinstance(candidate, dict):
                continue

            symbol = candidate.get('symbol', 'Unknown')
            score_data = candidate.get('score', {})

            results_by_symbol[symbol] = {
                'trades': score_data.get('signal_count', 0),
                'win_rate': score_data.get('win_rate', 0.0),
                'score': score_data.get('average_score', 0.0),
                'trigger': candidate.get('trigger', {}),
                'confirmation': candidate.get('confirmation', {}),
                'baseline': candidate.get('baseline', {}),
                'volume': candidate.get('volume', {}),
            }

    return results_by_symbol

def analyze_candidate_file(category, timeframe):
    """Analyze a candidate file."""
    filepath = CANDIDATES_DIR / f"discovery_candidates_{category}_{timeframe}.json"

    if not filepath.exists():
        return None

    data = load_json(filepath)
    if not data:
        return None

    strategies = data.get('strategies', [])
    return len(strategies)

def print_summary():
    """Print comprehensive summary."""
    categories = {
        'spot_fx_tier3': {'symbols': ['EURNOK', 'USDZAR', 'USDNOK'], 'name': 'Spot FX Tier3'},
        'spot_fx_tier4': {'symbols': ['USDMXN'], 'name': 'Spot FX Tier4'}
    }
    timeframes = ['H1', 'H4', 'D1']

    print("=" * 80)
    print("DISCOVERY SUMMARY: SPOT FX TIER3 AND TIER4")
    print("=" * 80)
    print()

    for category_key, category_info in categories.items():
        print(f"\n{'=' * 80}")
        print(f"Category: {category_info['name']} ({len(category_info['symbols'])} symbols)")
        print(f"{'=' * 80}")

        total_signals = 0
        total_candidates = 0

        for tf in timeframes:
            print(f"\n--- {tf} Timeframe ---")

            # Analyze discovery file
            results = analyze_discovery_file(category_key, tf)

            if results:
                tf_signals = 0
                tf_symbols = 0

                for symbol, metrics in results.items():
                    trades = metrics['trades']
                    if trades > 0:
                        tf_symbols += 1
                        tf_signals += trades
                        print(f"  {symbol}: {trades} trades, WR: {metrics['win_rate']:.1%}, Score: {metrics['score']:.2f}")

                print(f"  → {tf_symbols} symbols with signals, {tf_signals} total signals")
                total_signals += tf_signals
            else:
                print(f"  No discovery results")

            # Analyze candidate file
            strategies = analyze_candidate_file(category_key, tf)
            if strategies is not None:
                print(f"  → {strategies} strategies")
                total_candidates += strategies
            else:
                print(f"  → No strategies file")

        print(f"\n{category_info['name']} Totals:")
        print(f"  Total Signals: {total_signals}")
        print(f"  Total Strategies: {total_candidates}")
        print(f"  Symbol Coverage: {len(category_info['symbols'])} symbols")

    print("\n" + "=" * 80)
    print("CROSS-CATEGORY COMPARISON")
    print("=" * 80)

    # Get totals for comparison
    tier3_signals = 0
    tier3_candidates = 0
    tier4_signals = 0
    tier4_candidates = 0

    for tf in timeframes:
        results = analyze_discovery_file('spot_fx_tier3', tf)
        if results:
            tier3_signals += sum(r['trades'] for r in results.values())

        candidates = analyze_candidate_file('spot_fx_tier3', tf)
        if candidates:
            tier3_candidates += candidates

        results = analyze_discovery_file('spot_fx_tier4', tf)
        if results:
            tier4_signals += sum(r['trades'] for r in results.values())

        candidates = analyze_candidate_file('spot_fx_tier4', tf)
        if candidates:
            tier4_candidates += candidates

    print(f"\nSpot FX Tier3 (3 symbols):")
    print(f"  Total Signals: {tier3_signals}")
    print(f"  Total Candidates: {tier3_candidates}")

    print(f"\nSpot FX Tier4 (1 symbol):")
    print(f"  Total Signals: {tier4_signals}")
    print(f"  Total Candidates: {tier4_candidates}")

    print(f"\nCombined Total:")
    print(f"  Total Signals: {tier3_signals + tier4_signals}")
    print(f"  Total Candidates: {tier3_candidates + tier4_candidates}")
    print(f"  Total Symbols: 4")

if __name__ == '__main__':
    print_summary()
