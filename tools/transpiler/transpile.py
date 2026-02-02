#!/usr/bin/env python3
"""
MT5 to Python Transpiler CLI

Semi-automated transpiler for converting MT5 (.mq5) indicators to Python.
This tool parses MQL5 source code and generates Python indicator classes
following the DiscoveryEngine architecture patterns.

Usage:
    # Basic usage - generate Python code from MQ5 file
    python tools/transpiler/transpile.py path/to/indicator.mq5

    # Write to output file
    python tools/transpiler/transpile.py input.mq5 --output output.py

    # Specify indicator type
    python tools/transpiler/transpile.py input.mq5 --type trigger

    # Auto-detect category and place in correct directory
    python tools/transpiler/transpile.py input.mq5 --auto-organize

    # Validate generated code (compile check)
    python tools/transpiler/transpile.py input.mq5 --validate

Examples:
    # Transpile ALMA indicator
    python tools/transpiler/transpile.py \\
        MT5/Indicators/StonehillFOREX/UntestedMT5/Baseline/ALMA/ALMA.mq5 \\
        --output DiscoveryEngine/indicators/baseline/alma_transpiled.py

    # Transpile with automatic organization
    python tools/transpiler/transpile.py \\
        MT5/Indicators/StonehillFOREX/UntestedMT5/Baseline/ALMA/ALMA.mq5 \\
        --auto-organize
"""

import argparse
import ast
import sys
import logging
from pathlib import Path
from typing import Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from tools.transpiler.mq5_parser import MQ5Parser
from tools.transpiler.python_ast_generator import (
    generate_indicator_ast,
    unparse_indicator_ast,
    GeneratorConfig
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("transpiler")


# Mapping of directory names to indicator types
CATEGORY_TYPE_MAP = {
    "baseline": "baseline",
    "trigger": "trigger",
    "confirmation": "confirmation",
    "volume": "volume",
    "volatility": "volatility",
    "trend": "baseline",  # Trend indicators use baseline type
    "momentum": "trigger",  # Momentum indicators use trigger type
}


def detect_indicator_type_from_path(file_path: Path) -> str:
    """
    Detect indicator type from file path directory structure.

    Args:
        file_path: Path to the .mq5 file

    Returns:
        Indicator type (baseline, trigger, confirmation, volume)
    """
    path_parts = file_path.parts
    path_lower = file_path.as_posix().lower()

    # Check for known directory names in path
    for category, indicator_type in CATEGORY_TYPE_MAP.items():
        if category in path_lower:
            return indicator_type

    # Default to baseline if can't detect
    logger.warning(
        f"Could not detect indicator type from path: {file_path}. "
        f"Defaulting to 'baseline'. Use --type to specify manually."
    )
    return "baseline"


def get_output_path_from_input(input_path: Path, indicator_type: str) -> Path:
    """
    Generate output path based on input file path and indicator type.

    Args:
        input_path: Path to the input .mq5 file
        indicator_type: Type of indicator (baseline, trigger, etc.)

    Returns:
        Path where the Python file should be written
    """
    # Get the indicator name from file name
    indicator_name = input_path.stem  # Remove .mq5 extension

    # Map indicator type to directory
    type_to_dir = {
        "baseline": "baseline",
        "trigger": "trigger",
        "confirmation": "confirmation",
        "volume": "volume"
    }

    # Ensure indicator type is valid
    if indicator_type not in type_to_dir:
        raise ValueError(
            f"Invalid indicator type: {indicator_type}. "
            f"Must be one of: {list(type_to_dir.keys())}"
        )

    # Build output path
    output_dir = Path("DiscoveryEngine/indicators") / type_to_dir[indicator_type]
    output_file = output_dir / f"{indicator_name.lower()}.py"

    return output_file


def validate_generated_code(code: str) -> tuple[bool, str]:
    """
    Validate that generated Python code compiles without syntax errors.

    Args:
        code: Generated Python source code

    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        ast.parse(code)
        return True, ""
    except SyntaxError as e:
        return False, f"Syntax error: {e}"


def transpile_file(
    input_path: Path,
    output_path: Optional[Path] = None,
    indicator_type: str = "baseline",
    validate: bool = False,
    auto_organize: bool = False
) -> str:
    """
    Transpile a single .mq5 file to Python.

    Args:
        input_path: Path to the input .mq5 file
        output_path: Optional path to write the output .py file
        indicator_type: Type of indicator (baseline, trigger, confirmation, volume)
        validate: Whether to validate the generated code
        auto_organize: Whether to auto-detect type and organize output

    Returns:
        Generated Python source code

    Raises:
        FileNotFoundError: If input file doesn't exist
        ValueError: If transpilation fails
    """
    # Check input file exists
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    logger.info(f"Parsing MQL5 file: {input_path}")

    # Parse MQL5 file
    parser = MQ5Parser()
    try:
        parse_result = parser.parse_file(str(input_path))
    except Exception as e:
        raise ValueError(f"Failed to parse MQL5 file: {e}")

    logger.info(f"Extracted indicator: {parse_result.metadata.indicator_name}")
    logger.info(f"  Parameters: {len(parse_result.input_parameters)}")
    logger.info(f"  Buffers: {len(parse_result.buffers)}")
    logger.info(f"  Functions: {len(parse_result.functions)}")

    # Detect indicator type if auto-organize is enabled
    if auto_organize:
        indicator_type = detect_indicator_type_from_path(input_path)
        logger.info(f"Auto-detected indicator type: {indicator_type}")

    # Generate Python AST
    logger.info(f"Generating Python code (type: {indicator_type})...")

    config = GeneratorConfig(
        indicator_type=indicator_type,
        docstring=f"Ported from {input_path.name}"
    )

    try:
        python_ast = generate_indicator_ast(parse_result, config)
    except Exception as e:
        raise ValueError(f"Failed to generate Python AST: {e}")

    # Convert AST to source code
    try:
        source_code = unparse_indicator_ast(python_ast)
    except Exception as e:
        raise ValueError(f"Failed to generate source code: {e}")

    # Validate if requested
    if validate:
        logger.info("Validating generated code...")
        is_valid, error_msg = validate_generated_code(source_code)
        if not is_valid:
            raise ValueError(f"Generated code validation failed: {error_msg}")
        logger.info("✓ Code validation passed")

    # Determine output path
    if output_path is None and auto_organize:
        output_path = get_output_path_from_input(input_path, indicator_type)
        logger.info(f"Auto-organized output path: {output_path}")

    # Write to file if output path specified
    if output_path is not None:
        # Create parent directories if needed
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Write file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(source_code)

        logger.info(f"✓ Generated Python file: {output_path}")

    return source_code


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="MT5 to Python Transpiler - Convert .mq5 indicators to Python",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic transpilation (print to stdout)
  python transpile.py indicator.mq5

  # Write to file
  python transpile.py indicator.mq5 --output output.py

  # Specify indicator type
  python transpile.py indicator.mq5 --type trigger

  # Auto-detect type and organize
  python transpile.py indicator.mq5 --auto-organize

  # Validate generated code
  python transpile.py indicator.mq5 --validate

Indicator Types:
  baseline    - Trend filters and baseline indicators (default)
  trigger     - Entry signal indicators (momentum)
  confirmation - Confirmation indicators
  volume      - Volume/volatility indicators

For more information, see tools/transpiler/README.md
        """
    )

    parser.add_argument(
        "input",
        type=Path,
        help="Path to the input .mq5 file"
    )

    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=None,
        help="Path to the output .py file (default: print to stdout)"
    )

    parser.add_argument(
        "-t", "--type",
        choices=["baseline", "trigger", "confirmation", "volume"],
        default="baseline",
        help="Indicator type (default: baseline)"
    )

    parser.add_argument(
        "-a", "--auto-organize",
        action="store_true",
        help="Auto-detect indicator type from path and organize output file"
    )

    parser.add_argument(
        "-v", "--validate",
        action="store_true",
        help="Validate generated Python code (compile check)"
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )

    args = parser.parse_args()

    # Set logging level
    if args.verbose:
        logging.getLogger("transpiler").setLevel(logging.DEBUG)

    # Transpile the file
    try:
        source_code = transpile_file(
            input_path=args.input,
            output_path=args.output,
            indicator_type=args.type,
            validate=args.validate,
            auto_organize=args.auto_organize
        )

        # Print to stdout if no output file specified
        if args.output is None:
            print("\n" + "=" * 70)
            print("GENERATED PYTHON CODE:")
            print("=" * 70)
            print(source_code)
            print("=" * 70)

        return 0

    except FileNotFoundError as e:
        logger.error(str(e))
        return 1

    except ValueError as e:
        logger.error(f"Transpilation failed: {e}")
        return 1

    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
