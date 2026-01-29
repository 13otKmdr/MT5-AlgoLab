"""
Validate Workflow Output Against Schema
Checks that all required fields are present with correct types as defined in .agent/workflows/discovery.md

Returns validation status and list of errors if any.
"""
import json
import argparse
from pathlib import Path
from typing import Tuple, List


# Schema definition from .agent/workflows/discovery.md
WORKFLOW_SCHEMA = {
    "discovery": {
        "bars_tested": (int, float),  # Allow both int and float for numeric
        "trades": (int, float),
        "win_rate": (int, float),
        "error": (str, type(None))
    },
    "strategy": {
        "bars_tested": (int, float),
        "trades": (int, float),
        "win_rate": (int, float),
        "profit_factor": (int, float),
        "sharpe_ratio": (int, float),
        "pl_percent": (int, float),
        "drawdown": (int, float),
        "error": (str, type(None))
    }
}


def validate_entry(entry: dict, index: int) -> List[str]:
    """Validate a single report entry against schema."""
    errors = []

    # Check required top-level fields
    if 'symbol' not in entry:
        errors.append(f"Entry {index}: Missing 'symbol' field")

    # Validate each section
    for section_name, section_schema in WORKFLOW_SCHEMA.items():
        if section_name not in entry:
            errors.append(f"Entry {index}: Missing '{section_name}' section")
            continue

        section = entry[section_name]
        if not isinstance(section, dict):
            errors.append(f"Entry {index}.{section_name}: Expected dict, got {type(section).__name__}")
            continue

        for field, expected_types in section_schema.items():
            if field not in section:
                errors.append(f"Entry {index}.{section_name}: Missing field '{field}'")
            elif not isinstance(section[field], expected_types):
                actual_type = type(section[field]).__name__
                expected_names = [t.__name__ for t in expected_types] if isinstance(expected_types, tuple) else [expected_types.__name__]
                errors.append(f"Entry {index}.{section_name}.{field}: Expected {'/'.join(expected_names)}, got {actual_type}")

    return errors


def validate_report(report: list) -> Tuple[bool, List[str]]:
    """Validate entire report against workflow schema.

    Returns:
        (is_valid, errors) tuple
    """
    all_errors = []

    if not isinstance(report, list):
        return False, ["Report must be a list"]

    for i, entry in enumerate(report):
        entry_errors = validate_entry(entry, i)
        all_errors.extend(entry_errors)

    return len(all_errors) == 0, all_errors


def validate_file(filepath: str) -> Tuple[bool, List[str]]:
    """Validate a workflow report file.

    Returns:
        (is_valid, errors) tuple
    """
    path = Path(filepath)

    if not path.exists():
        return False, [f"File not found: {filepath}"]

    try:
        with open(path, 'r') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        return False, [f"Invalid JSON: {e}"]

    # Handle both direct list and wrapped format
    if isinstance(data, list):
        report = data
    elif isinstance(data, dict) and 'report' in data:
        report = data['report']
    else:
        return False, ["Expected list or dict with 'report' key"]

    return validate_report(report)


def main():
    parser = argparse.ArgumentParser(description="Validate Workflow Output")
    parser.add_argument('--file', type=str, required=True, help='Path to workflow report JSON')
    parser.add_argument('--verbose', '-v', action='store_true', help='Show all errors')
    args = parser.parse_args()

    is_valid, errors = validate_file(args.file)

    if is_valid:
        print(f"[VALID] {args.file}")
        print("   All fields present with correct types")
    else:
        print(f"[INVALID] {args.file}")
        print(f"   Found {len(errors)} error(s)")

        if args.verbose:
            for err in errors:
                print(f"   - {err}")
        else:
            # Show first 5 errors
            for err in errors[:5]:
                print(f"   - {err}")
            if len(errors) > 5:
                print(f"   ... and {len(errors) - 5} more (use -v to see all)")

    return 0 if is_valid else 1


if __name__ == "__main__":
    exit(main())
