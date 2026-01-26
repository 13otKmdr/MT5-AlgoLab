"""
Automatic Timeframe Parameter Scaling

Scales indicator periods and settings based on target timeframe relative to H1 base.
This allows maintaining a single set of H1-optimized configs while running on any timeframe.

Scaling Philosophy:
- H1 is the base reference (scaling factor = 1.0)
- Indicator periods scale by sqrt(timeframe_ratio) - not linear because noise doesn't scale linearly
- forward_bars scales inversely to maintain similar real-world evaluation duration
- data_count adjusts to maintain appropriate history depth

Usage:
    from DiscoveryEngine.utils.timeframe_scaling import scale_config_for_timeframe

    config = load_json(config_path)
    scaled_config = scale_config_for_timeframe(config)  # Auto-detects timeframe from config
"""
import copy
import math
import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)

# Timeframe definitions (minutes per bar)
TIMEFRAME_MINUTES = {
    'M1': 1,
    'M5': 5,
    'M15': 15,
    'M30': 30,
    'H1': 60,
    'H4': 240,
    'D1': 1440,
    'W1': 10080,
    'MN1': 43200
}

# Base reference timeframe
BASE_TIMEFRAME = 'H1'

# Scaling factors for different parameter types
# Using sqrt scaling for most indicator periods - balances responsiveness vs noise filtering
PERIOD_SCALE_EXPONENT = 0.5  # sqrt scaling

# Settings that should NOT be scaled (thresholds, ratios, etc.)
NON_SCALABLE_PARAMS = {
    'threshold', 'sensitivity', 'signal_type', 'enabled', 'name', 'type',
    'fast_period', 'slow_period', 'signal_period'  # MACD-style params need special handling
}

# Recommended forward_bars by timeframe (real-world ~1 day evaluation)
FORWARD_BARS_MAP = {
    'M1': 60,    # 60 minutes = 1 hour
    'M5': 48,    # 4 hours
    'M15': 32,   # 8 hours
    'M30': 16,   # 8 hours
    'H1': 14,    # 14 hours (~1 trading session)
    'H4': 5,     # 20 hours (~1 day)
    'D1': 5,     # 5 days (~1 week)
    'W1': 3,     # 3 weeks
    'MN1': 2     # 2 months
}

# Recommended data_count by timeframe
DATA_COUNT_MAP = {
    'M1': 10000,   # ~7 days
    'M5': 10000,   # ~35 days
    'M15': 8000,   # ~80 days
    'M30': 6000,   # ~125 days
    'H1': 5000,    # ~208 days
    'H4': 3000,    # ~500 days
    'D1': 2500,    # ~7 years
    'W1': 500,     # ~10 years
    'MN1': 120     # ~10 years
}


def get_scaling_factor(target_timeframe: str, base_timeframe: str = BASE_TIMEFRAME) -> float:
    """
    Calculate the scaling factor for indicator periods.

    Args:
        target_timeframe: The timeframe to scale to (e.g., 'H4', 'D1')
        base_timeframe: The base reference timeframe (default: 'H1')

    Returns:
        Scaling factor (e.g., 1.5 for H4 relative to H1)
    """
    if target_timeframe not in TIMEFRAME_MINUTES:
        logger.warning(f"Unknown timeframe {target_timeframe}, using scale factor 1.0")
        return 1.0

    if base_timeframe not in TIMEFRAME_MINUTES:
        base_timeframe = BASE_TIMEFRAME

    target_mins = TIMEFRAME_MINUTES[target_timeframe]
    base_mins = TIMEFRAME_MINUTES[base_timeframe]

    ratio = target_mins / base_mins

    # Apply sqrt scaling for balanced responsiveness
    scale_factor = math.pow(ratio, PERIOD_SCALE_EXPONENT)

    return scale_factor


def scale_period_value(value: int, scale_factor: float, min_val: int = 2) -> int:
    """Scale a single period value and round to nearest integer."""
    scaled = round(value * scale_factor)
    return max(scaled, min_val)


def scale_param_range(range_def: List[int], scale_factor: float) -> List[int]:
    """
    Scale a parameter range [min, max, step].

    Args:
        range_def: [min_val, max_val, step]
        scale_factor: Multiplier for period values

    Returns:
        Scaled [min_val, max_val, step]
    """
    if not isinstance(range_def, list) or len(range_def) != 3:
        return range_def

    min_val, max_val, step = range_def

    scaled_min = scale_period_value(min_val, scale_factor)
    scaled_max = scale_period_value(max_val, scale_factor)
    scaled_step = max(scale_period_value(step, scale_factor), 1)

    # Ensure max > min
    if scaled_max <= scaled_min:
        scaled_max = scaled_min + scaled_step

    return [scaled_min, scaled_max, scaled_step]


def scale_indicator_config(indicator: Dict, scale_factor: float) -> Dict:
    """
    Scale an indicator configuration's param_ranges.

    Args:
        indicator: Indicator config dict with 'param_ranges'
        scale_factor: Multiplier for period values

    Returns:
        Scaled indicator config (new dict, original unchanged)
    """
    scaled = copy.deepcopy(indicator)

    if 'param_ranges' not in scaled:
        return scaled

    param_ranges = scaled['param_ranges']

    for param_name, range_def in param_ranges.items():
        # Skip non-scalable parameters
        if param_name.lower() in NON_SCALABLE_PARAMS:
            continue

        # Skip non-list values (fixed params)
        if not isinstance(range_def, list):
            continue

        # Scale the range
        param_ranges[param_name] = scale_param_range(range_def, scale_factor)

    return scaled


def scale_config_for_timeframe(config: Dict, target_timeframe: Optional[str] = None) -> Dict:
    """
    Scale a complete discovery config for the target timeframe.

    If target_timeframe is None, reads it from config['symbol_settings']['timeframe'].

    Args:
        config: Full config dict (trigger/confirmation/baseline/volume analyzer)
        target_timeframe: Override timeframe (if None, uses config's timeframe)

    Returns:
        Scaled config (new dict, original unchanged)
    """
    scaled = copy.deepcopy(config)

    # Get target timeframe
    if target_timeframe is None:
        target_timeframe = scaled.get('symbol_settings', {}).get('timeframe', BASE_TIMEFRAME)

    # If already H1, no scaling needed
    if target_timeframe == BASE_TIMEFRAME:
        logger.debug(f"Timeframe is {BASE_TIMEFRAME}, no scaling applied")
        return scaled

    scale_factor = get_scaling_factor(target_timeframe)
    logger.info(f"Scaling config for {target_timeframe} (factor: {scale_factor:.2f})")

    # Scale symbol_settings
    if 'symbol_settings' in scaled:
        settings = scaled['symbol_settings']

        # Update forward_bars
        if target_timeframe in FORWARD_BARS_MAP:
            old_fb = settings.get('forward_bars', 14)
            settings['forward_bars'] = FORWARD_BARS_MAP[target_timeframe]
            logger.debug(f"  forward_bars: {old_fb} -> {settings['forward_bars']}")

        # Update data_count
        if target_timeframe in DATA_COUNT_MAP:
            old_dc = settings.get('data_count', 5000)
            settings['data_count'] = DATA_COUNT_MAP[target_timeframe]
            logger.debug(f"  data_count: {old_dc} -> {settings['data_count']}")

    # Scale indicators (trigger stage)
    if 'indicators' in scaled:
        scaled['indicators'] = [
            scale_indicator_config(ind, scale_factor)
            for ind in scaled['indicators']
            if isinstance(ind, dict)
        ]

    # Scale confirmations (confirmation stage)
    if 'confirmations' in scaled:
        scaled['confirmations'] = [
            scale_indicator_config(conf, scale_factor)
            for conf in scaled['confirmations']
            if isinstance(conf, dict)
        ]

    # Scale baselines (baseline stage)
    if 'baselines' in scaled:
        scaled['baselines'] = [
            scale_indicator_config(base, scale_factor)
            for base in scaled['baselines']
            if isinstance(base, dict)
        ]

    # Scale volumes (volume stage)
    if 'volumes' in scaled:
        scaled['volumes'] = [
            scale_indicator_config(vol, scale_factor)
            for vol in scaled['volumes']
            if isinstance(vol, dict)
        ]

    # Scale exits (exit stage)
    if 'exits' in scaled:
        scaled['exits'] = [
            scale_indicator_config(ex, scale_factor)
            for ex in scaled['exits']
            if isinstance(ex, dict)
        ]

    # Disable top_n filtering for longer timeframes (prevents cascade failures)
    if target_timeframe in ['H4', 'D1', 'W1', 'MN1']:
        if scaled.get('top_n_per_symbol', 0) > 0:
            logger.debug(f"  Disabling top_n_per_symbol filter for {target_timeframe}")
            scaled['top_n_per_symbol'] = 0

    return scaled


def create_scaled_config_from_base(base_config: Dict, target_timeframe: str) -> Dict:
    """
    Create a new config for a different timeframe from an H1 base config.

    This is useful for generating timeframe-specific configs from a template.

    Args:
        base_config: H1 config to use as template
        target_timeframe: Target timeframe (e.g., 'H4', 'D1')

    Returns:
        New config scaled for target timeframe
    """
    scaled = copy.deepcopy(base_config)

    # Update timeframe in settings
    if 'symbol_settings' in scaled:
        scaled['symbol_settings']['timeframe'] = target_timeframe

    # Update output file name if present
    if 'output_file' in scaled:
        old_output = scaled['output_file']
        # Replace H1 with target timeframe in filename
        new_output = old_output.replace('_H1', f'_{target_timeframe}')
        new_output = new_output.replace('_h1', f'_{target_timeframe.lower()}')
        if new_output == old_output:
            # No H1 found, append timeframe
            parts = old_output.rsplit('.', 1)
            new_output = f"{parts[0]}_{target_timeframe}.{parts[1]}" if len(parts) > 1 else f"{old_output}_{target_timeframe}"
        scaled['output_file'] = new_output

    # Update input file references
    for key in ['trigger_results_file', 'confirmation_results_file', 'baseline_results_file']:
        if key in scaled:
            old_file = scaled[key]
            new_file = old_file.replace('_H1', f'_{target_timeframe}')
            new_file = new_file.replace('_h1', f'_{target_timeframe.lower()}')
            scaled[key] = new_file

    # Now apply parameter scaling
    return scale_config_for_timeframe(scaled, target_timeframe)


# Convenience function for use in analyzers
def apply_timeframe_scaling(config: Dict) -> Dict:
    """
    Apply automatic timeframe scaling to a config.

    This is the main entry point for analyzer scripts.
    Call this after loading the config JSON.

    Args:
        config: Loaded config dict

    Returns:
        Scaled config (or original if H1)
    """
    return scale_config_for_timeframe(config)
