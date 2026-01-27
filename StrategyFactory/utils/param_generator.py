"""
Parameter Generator Utility
Generates parameter combinations from param_ranges for exit indicator optimization.
"""
from typing import Dict, List, Any


def generate_param_combinations(exit_config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Generate all parameter combinations from param_ranges.

    Args:
        exit_config: Exit indicator configuration with optional param_ranges.
            Example:
            {
                "name": "TRIX",
                "params": {"period": 7},
                "param_ranges": {"period": [5, 15, 2]}  # [start, end, step]
            }

    Returns:
        List of parameter dicts, one for each combination to test.
        Example: [{"period": 5}, {"period": 7}, {"period": 9}, ...]
    """
    ranges = exit_config.get('param_ranges', {})
    defaults = exit_config.get('params', {})

    # No ranges defined - return defaults only
    if not ranges:
        return [defaults.copy()] if defaults else [{}]

    param_sets = []

    for key, r in ranges.items():
        # Validate range format: [start, end, step]
        if isinstance(r, list) and len(r) == 3:
            start, end, step = r
            for v in range(start, end + 1, step):
                params = defaults.copy()
                params[key] = v
                param_sets.append(params)
        elif isinstance(r, list):
            # Direct list of values (e.g., [7, 14, 21])
            for v in r:
                params = defaults.copy()
                params[key] = v
                param_sets.append(params)

    return param_sets if param_sets else [defaults.copy()] if defaults else [{}]
