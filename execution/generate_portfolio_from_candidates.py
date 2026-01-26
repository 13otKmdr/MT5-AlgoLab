"""
Generate Portfolio File from Discovery Candidates
Converts discovery_candidates format to DynamicNNFX portfolio format for backtesting.
"""
import json
import argparse
from pathlib import Path
from datetime import datetime


def generate_portfolio(input_file: str, output_file: str, description: str = None, symbol_suffix: str = ""):
    """
    Convert candidates to portfolio format.

    Args:
        input_file: Path to candidates JSON file
        output_file: Path to output portfolio JSON
        description: Portfolio description
        symbol_suffix: Suffix to add to symbols (e.g., ".sim")
    """
    with open(input_file, 'r') as f:
        data = json.load(f)

    candidates = data.get('strategies', data)  # Handle both formats
    timeframe = data.get('timeframe', 'H1')

    if description is None:
        description = f"Discovery Portfolio - {timeframe}"

    portfolio = {
        "description": description,
        "timeframe": timeframe,
        "generated": datetime.now().isoformat(),
        "source": str(input_file),
        "strategies": []
    }

    for candidate in candidates:
        symbol = candidate['symbol']
        if symbol_suffix and not symbol.endswith(symbol_suffix):
            symbol = symbol + symbol_suffix

        # Convert candidate format to DynamicNNFX format
        strategy_entry = {
            "symbol": symbol,
            "strategy": {
                "name": "DynamicNNFX",
                "c1": candidate['trigger'],  # trigger -> c1
                "c2": candidate['confirmation'],  # confirmation -> c2
                "baseline": candidate['baseline'],
                "volume": candidate['volume'],
                "exit": candidate.get('exit'),  # May be null
                "atr_period": candidate.get('risk', {}).get('atr_period', 14),
                "atr_multiplier": candidate.get('risk', {}).get('atr_multiplier_sl', 1.5),
                "tp1_multiplier": candidate.get('risk', {}).get('atr_multiplier_tp', 1.0)
            }
        }

        portfolio['strategies'].append(strategy_entry)

    # Save portfolio
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w') as f:
        json.dump(portfolio, f, indent=2)

    print(f"Generated portfolio: {output_file}")
    print(f"  - {len(portfolio['strategies'])} strategies")
    print(f"  - Timeframe: {timeframe}")
    print(f"  - Symbol suffix: '{symbol_suffix}'")

    return portfolio


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate Portfolio from Discovery Candidates")
    parser.add_argument('--input', '-i', required=True, help='Input candidates JSON file')
    parser.add_argument('--output', '-o', required=True, help='Output portfolio JSON file')
    parser.add_argument('--description', '-d', help='Portfolio description')
    parser.add_argument('--suffix', '-s', default='', help='Symbol suffix (e.g., ".sim")')

    args = parser.parse_args()

    generate_portfolio(args.input, args.output, args.description, args.suffix)
