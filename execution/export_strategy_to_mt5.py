"""
MT5 Strategy Exporter
Generates MT5 Expert Advisor code from discovered NNFX strategy JSON configs.
Reads strategy definitions and renders MQL5 templates with indicator-specific code.
"""
import json
import logging
import argparse
import hashlib
from pathlib import Path
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("MT5Exporter")

def load_template(template_path):
    """Load template file content."""
    try:
        with open(template_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        logger.error(f"Template file not found: {template_path}")
        return None
    except Exception as e:
        logger.error(f"Error loading template {template_path}: {e}")
        return None

def load_strategies(input_path):
    """Load strategy JSON config file."""
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        logger.info(f"Loaded strategies from {input_path.name}")
        return data
    except FileNotFoundError:
        logger.error(f"Input file not found: {input_path}")
        return None
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in {input_path}: {e}")
        return None

def generate_magic_number(symbol, timeframe, trigger_name):
    """Generate unique magic number based on strategy parameters."""
    key = f"{symbol}_{timeframe}_{trigger_name}".encode('utf-8')
    hash_val = hashlib.md5(key).hexdigest()[:8]
    return int(hash_val, 16)

def generate_strategy_name(strategy):
    """Generate EA filename from strategy parameters."""
    symbol = strategy['symbol'].replace('.', '_')
    timeframe = strategy['timeframe']
    trigger = strategy['trigger']['name']
    return f"{symbol}_{timeframe}_{trigger}_EA"

# Indicator mapping: Python name -> MQL5 function and parameter info
INDICATOR_MAPPING = {
    # Trend Indicators
    'ALMA': {
        'function': 'CalculateALMA',
        'params': [{'name': 'period', 'default': 200}, {'name': 'offset', 'default': 0.85}, {'name': 'sigma', 'default': 6.0}],
        'buffers': 1
    },
    'JMA': {
        'function': 'CalculateJMA',
        'params': [{'name': 'period', 'default': 20}],
        'buffers': 1
    },
    'TEMA': {
        'function': 'CalculateTEMA',
        'params': [{'name': 'period', 'default': 20}],
        'buffers': 1
    },
    'DEMA': {
        'function': 'CalculateDEMA',
        'params': [{'name': 'period', 'default': 20}],
        'buffers': 1
    },
    'KAMA': {
        'function': 'CalculateKAMA',
        'params': [{'name': 'period', 'default': 20}, {'name': 'fast_ema', 'default': 2}, {'name': 'slow_ema', 'default': 30}],
        'buffers': 1
    },
    'HULLMA': {
        'function': 'CalculateHullMA',
        'params': [{'name': 'period', 'default': 20}],
        'buffers': 1
    },
    'HULL_MA': {
        'function': 'CalculateHullMA',
        'params': [{'name': 'period', 'default': 20}],
        'buffers': 1
    },
    'ZLEMA': {
        'function': 'CalculateZLEMA',
        'params': [{'name': 'period', 'default': 20}],
        'buffers': 1
    },
    'EMA': {
        'function': 'CalculateEMA',
        'params': [{'name': 'period', 'default': 200}],
        'buffers': 1
    },
    'SMA': {
        'function': 'CalculateSMA',
        'params': [{'name': 'period', 'default': 200}],
        'buffers': 1
    },

    # Momentum Oscillators
    'RSI': {
        'function': 'CalculateRSI',
        'params': [{'name': 'period', 'default': 14}],
        'buffers': 1
    },
    'CCI': {
        'function': 'CalculateCCI',
        'params': [{'name': 'period', 'default': 14}],
        'buffers': 1
    },
    'TRIX': {
        'function': 'CalculateTRIX',
        'params': [{'name': 'period', 'default': 14}],
        'buffers': 1
    },
    'MOMENTUM': {
        'function': 'CalculateMomentum',
        'params': [{'name': 'period', 'default': 14}],
        'buffers': 1
    },
    'ROC': {
        'function': 'CalculateROC',
        'params': [{'name': 'period', 'default': 14}],
        'buffers': 1
    },
    'AROON': {
        'function': 'CalculateAroon',
        'params': [{'name': 'period', 'default': 14}],
        'buffers': 1
    },
    'QQE': {
        'function': 'CalculateQQE',
        'params': [{'name': 'period', 'default': 14}],
        'buffers': 1
    },
    'WILLIAMSR': {
        'function': 'CalculateWilliamsR',
        'params': [{'name': 'period', 'default': 14}],
        'buffers': 1
    },
    'WILLIAMS_R': {
        'function': 'CalculateWilliamsR',
        'params': [{'name': 'period', 'default': 14}],
        'buffers': 1
    },
    'STOCHASTIC': {
        'function': 'CalculateStochastic',
        'params': [{'name': 'k_period', 'default': 14}, {'name': 'd_period', 'default': 3}],
        'buffers': 1
    },
    'AWESOMEOSCILLATOR': {
        'function': 'CalculateAwesomeOscillator',
        'params': [],
        'buffers': 1
    },
    'AO': {
        'function': 'CalculateAwesomeOscillator',
        'params': [],
        'buffers': 1
    },
    'SCHAFFTRENDCYCLE': {
        'function': 'CalculateSchaffTrendCycle',
        'params': [],
        'buffers': 1
    },
    'STC': {
        'function': 'CalculateSchaffTrendCycle',
        'params': [],
        'buffers': 1
    },

    # Directional Indicators
    'ADX': {
        'function': 'CalculateADX',
        'params': [{'name': 'period', 'default': 14}],
        'buffers': 1
    },
    'DMI': {
        'function': 'CalculateDMI',
        'params': [{'name': 'period', 'default': 14}],
        'buffers': 1
    },
    'VORTEX': {
        'function': 'CalculateVortex',
        'params': [{'name': 'period', 'default': 14}],
        'buffers': 1
    },

    # Volatility Indicators
    'ATR': {
        'function': 'CalculateATR',
        'params': [{'name': 'period', 'default': 14}],
        'buffers': 1
    },
    'KELTNER': {
        'function': 'CalculateKeltnerWidth',
        'params': [{'name': 'period', 'default': 20}, {'name': 'multiplier', 'default': 2.0}],
        'buffers': 1
    },
    'DONCHIAN': {
        'function': 'CalculateDonchianWidth',
        'params': [{'name': 'period', 'default': 20}],
        'buffers': 1
    },
    'BOLLINGER': {
        'function': 'CalculateBBWidth',
        'params': [{'name': 'period', 'default': 20}, {'name': 'std_dev', 'default': 2.0}],
        'buffers': 1
    },

    # Volume Indicators
    'OBV': {
        'function': 'CalculateOBV',
        'params': [],
        'buffers': 1
    },
    'MFI': {
        'function': 'CalculateMFI',
        'params': [{'name': 'period', 'default': 14}],
        'buffers': 1
    },
    'AD': {
        'function': 'CalculateAD',
        'params': [],
        'buffers': 1
    },
    'FORCEINDEX': {
        'function': 'CalculateForceIndex',
        'params': [{'name': 'period', 'default': 14}],
        'buffers': 1
    },
    'FORCE_INDEX': {
        'function': 'CalculateForceIndex',
        'params': [{'name': 'period', 'default': 14}],
        'buffers': 1
    },
    'WAE': {
        'function': 'CalculateWAE',
        'params': [{'name': 'sensitivity', 'default': 150}],
        'buffers': 1
    },
    'CMF': {
        'function': 'CalculateCMF',
        'params': [{'name': 'period', 'default': 20}],
        'buffers': 1
    },

    # MACD Variants
    'MACD': {
        'function': 'CalculateMACDHistogram',
        'params': [{'name': 'fast', 'default': 12}, {'name': 'slow', 'default': 26}, {'name': 'signal', 'default': 9}],
        'buffers': 1
    },
    'IMPULSE_MACD': {
        'function': 'CalculateImpulseMACD',
        'params': [{'name': 'fast', 'default': 12}, {'name': 'slow', 'default': 26}, {'name': 'signal', 'default': 9}],
        'buffers': 1
    },
    'IMPULSEMACD': {
        'function': 'CalculateImpulseMACD',
        'params': [{'name': 'fast', 'default': 12}, {'name': 'slow', 'default': 26}, {'name': 'signal', 'default': 9}],
        'buffers': 1
    },

    # Additional indicators (placeholders for future implementation)
    'ULTIMATEOSCILLATOR': {
        'function': 'CalculateUltimateOscillator',
        'params': [{'name': 'period1', 'default': 7}, {'name': 'period2', 'default': 14}, {'name': 'period3', 'default': 28}],
        'buffers': 1
    },
    'VOLUMEOSCILLATOR': {
        'function': 'CalculateVolumeOscillator',
        'params': [{'name': 'fast', 'default': 5}, {'name': 'slow', 'default': 10}],
        'buffers': 1
    },
}

def get_indicator_info(indicator_name):
    """Get indicator info from mapping, with fallback for unknown indicators."""
    name_upper = indicator_name.upper()
    if name_upper in INDICATOR_MAPPING:
        return INDICATOR_MAPPING[name_upper]
    else:
        logger.warning(f"Unknown indicator: {indicator_name}, using default")
        return {
            'function': f'Calculate{indicator_name}',
            'params': [],
            'buffers': 1
        }

def generate_indicator_params(strategy):
    """Generate MQL5 input parameter declarations for all indicators."""
    lines = []

    # Define helper to generate params for one indicator
    def add_indicator_params(prefix, config):
        if not config:
            return

        name = config.get('name', '')
        if not name:
            return

        info = get_indicator_info(name)
        params = config.get('params', {})

        # Generate input parameters
        for param_info in info['params']:
            param_name = param_info['name']
            # Use value from params dict if provided, otherwise use default
            if param_name in params:
                value = params[param_name]
            else:
                value = param_info['default']

            # Generate MQL5 input parameter line
            param_type = 'int' if isinstance(value, int) else 'double'
            lines.append(f'input {param_type}   Inp{prefix.capitalize()}{param_name.capitalize()} = {value};  // {name} {param_name}')

    # Generate parameters for each indicator slot
    add_indicator_params('trigger', strategy.get('trigger'))
    add_indicator_params('confirmation', strategy.get('confirmation'))
    add_indicator_params('baseline', strategy.get('baseline'))
    add_indicator_params('volume', strategy.get('volume'))
    add_indicator_params('exit', strategy.get('exit'))

    return '\n'.join(lines) if lines else '// No custom indicator parameters'

def generate_indicator_buffers(strategy):
    """Generate MQL5 indicator buffer array declarations."""
    lines = []

    def add_buffer(prefix, config):
        if not config or not config.get('name'):
            return

        name = config['name']
        info = get_indicator_info(name)
        buffer_name = f'g_{prefix.lower()}Buffer'

        # Declare buffer array
        lines.append(f'double         {buffer_name}[];  // {name} indicator buffer')
        lines.append(f'int            {buffer_name.replace("Buffer", "Size")} = 0;  // {name} buffer size')

    add_buffer('trigger', strategy.get('trigger'))
    add_buffer('confirmation', strategy.get('confirmation'))
    add_buffer('baseline', strategy.get('baseline'))
    add_buffer('volume', strategy.get('volume'))
    add_buffer('exit', strategy.get('exit'))

    return '\n'.join(lines) if lines else '// No indicator buffers'

def generate_indicator_init(strategy):
    """Generate MQL5 indicator initialization code for OnInit()."""
    lines = []

    def add_init(prefix, config):
        if not config or not config.get('name'):
            return

        name = config['name']
        info = get_indicator_info(name)
        params = config.get('params', {})
        buffer_name = f'g_{prefix.lower()}Buffer'

        # Build function call parameters
        param_values = []
        for param_info in info['params']:
            param_name = param_info['name']
            if param_name in params:
                value = params[param_name]
            else:
                value = param_info['default']
            param_values.append(f'Inp{prefix.capitalize()}{param_name.capitalize()}')

        param_str = ', '.join(param_values) if param_values else ''

        # Generate initialization code
        lines.append(f'   // Initialize {prefix} indicator: {name}')
        lines.append(f'   ArrayResize({buffer_name}, Bars(_Symbol, PERIOD_CURRENT));')
        lines.append(f'   ArrayInitialize({buffer_name}, 0.0);')

        # Generate the function call
        if param_str:
            func_call = f'   {info["function"]}(high, low, close, {param_str}, {buffer_name});'
        else:
            func_call = f'   {info["function"]}(high, low, close, {buffer_name});'

        lines.append(func_call)
        lines.append('')

    add_init('trigger', strategy.get('trigger'))
    add_init('confirmation', strategy.get('confirmation'))
    add_init('baseline', strategy.get('baseline'))
    add_init('volume', strategy.get('volume'))
    add_init('exit', strategy.get('exit'))

    return '\n'.join(lines) if lines else '// No indicators to initialize'

def generate_entry_logic(strategy):
    """
    Generate MQL5 code for CheckForEntry() function.
    Calls CheckEntrySignal() with indicator buffers.
    """
    lines = []

    # Get indicator configurations
    trigger = strategy.get('trigger', {})
    confirmation = strategy.get('confirmation', {})
    baseline = strategy.get('baseline', {})
    volume = strategy.get('volume', {})

    # Get signal type configurations
    trigger_sig_type = trigger.get('signal_type', 'cross_zero')
    trigger_threshold = trigger.get('threshold', 0.0)
    confirm_sig_type = confirmation.get('signal_type', 'cross_zero')
    confirm_threshold = confirmation.get('threshold', 0.0)
    volume_sig_type = volume.get('signal_type', 'threshold')
    volume_threshold = volume.get('threshold', 0.0)

    # Map signal types to enum values
    signal_type_map = {
        'cross_zero': 'SIGNAL_CROSS_ZERO',
        'cross_level': 'SIGNAL_CROSS_LEVEL',
        'direction': 'SIGNAL_DIRECTION',
        'threshold': 'SIGNAL_THRESHOLD'
    }

    trigger_signal_enum = signal_type_map.get(trigger_sig_type, 'SIGNAL_CROSS_ZERO')
    confirm_signal_enum = signal_type_map.get(confirm_sig_type, 'SIGNAL_CROSS_ZERO')
    volume_signal_enum = signal_type_map.get(volume_sig_type, 'SIGNAL_THRESHOLD')

    # Generate code
    lines.append('   // Prepare indicator data arrays')
    lines.append('   double high[], low[], close[];')
    lines.append('   ArraySetAsSeries(high, true);')
    lines.append('   ArraySetAsSeries(low, true);')
    lines.append('   ArraySetAsSeries(close, true);')
    lines.append('   CopyHigh(_Symbol, PERIOD_CURRENT, 0, 3, high);')
    lines.append('   CopyLow(_Symbol, PERIOD_CURRENT, 0, 3, low);')
    lines.append('   CopyClose(_Symbol, PERIOD_CURRENT, 0, 3, close);')
    lines.append('')

    # Generate signal configurations
    lines.append('   // Configure signal normalization')
    lines.append(f'   SNNFXSignalConfig triggerConfig;')
    lines.append(f'   triggerConfig.signal_type = {trigger_signal_enum};')
    lines.append(f'   triggerConfig.threshold = {trigger_threshold};')
    lines.append(f'   SNNFXSignalConfig confirmConfig;')
    lines.append(f'   confirmConfig.signal_type = {confirm_signal_enum};')
    lines.append(f'   confirmConfig.threshold = {confirm_threshold};')
    lines.append(f'   SNNFXSignalConfig volumeConfig;')
    lines.append(f'   volumeConfig.signal_type = {volume_signal_enum};')
    lines.append(f'   volumeConfig.threshold = {volume_threshold};')
    lines.append('')

    # Generate normalized signals arrays
    lines.append('   // Convert indicator buffers to normalized signals')
    lines.append('   double triggerSignals[], confirmSignals[], volumeSignals[];')
    lines.append(f'   BufferToSignals(g_triggerBuffer, triggerConfig, triggerSignals, 3);')
    lines.append(f'   BufferToSignals(g_confirmationBuffer, confirmConfig, confirmSignals, 3);')
    lines.append(f'   BufferToSignals(g_volumeBuffer, volumeConfig, volumeSignals, 3);')
    lines.append('')

    # Call CheckEntrySignal
    lines.append('   // Check for NNFX entry signal')
    lines.append('   int entrySignal = 0;')
    lines.append('   int signalDirection = 0;')
    lines.append('   if(CheckEntrySignal(triggerSignals, confirmSignals, g_baselineBuffer,')
    lines.append('                        volumeSignals, close, currentBarIndex, signalDirection))')
    lines.append('   {')
    lines.append('      entrySignal = signalDirection;')
    lines.append('      Print("Entry signal detected: ", (signalDirection > 0 ? "LONG" : "SHORT"));')
    lines.append('   }')

    return '\n'.join(lines)

def generate_exit_logic(strategy):
    """
    Generate MQL5 code for ManagePosition() exit check.
    Calls CheckExitSignal() with indicator buffers if exit indicator exists,
    otherwise only checks SL/TP/max hold.
    """
    lines = []

    # Get exit indicator configuration
    exit_ind = strategy.get('exit')

    # Generate code
    lines.append('   // Check exit conditions')
    lines.append('   bool exitSignal = false;')
    lines.append('   ENUM_EXIT_REASON exitReason;')
    lines.append('   double exitPrice;')
    lines.append('')

    if exit_ind:
        # Has exit indicator - use it
        exit_sig_type = exit_ind.get('signal_type', 'cross_zero')
        exit_threshold = exit_ind.get('threshold', 0.0)

        # Map signal type to enum
        signal_type_map = {
            'cross_zero': 'SIGNAL_CROSS_ZERO',
            'cross_level': 'SIGNAL_CROSS_LEVEL',
            'direction': 'SIGNAL_DIRECTION',
            'threshold': 'SIGNAL_THRESHOLD'
        }

        exit_signal_enum = signal_type_map.get(exit_sig_type, 'SIGNAL_CROSS_ZERO')

        # Convert exit buffer to signals
        lines.append('   // Convert exit indicator buffer to normalized signals')
        lines.append(f'   SNNFXSignalConfig exitConfig;')
        lines.append(f'   exitConfig.signal_type = {exit_signal_enum};')
        lines.append(f'   exitConfig.threshold = {exit_threshold};')
        lines.append('   double exitSignals[];')
        lines.append(f'   BufferToSignals(g_exitBuffer, exitConfig, exitSignals, 3);')
        lines.append('')

        # Get price data for exit check
        lines.append('   // Get price data for exit check')
        lines.append('   double high[], low[], close[];')
        lines.append('   ArraySetAsSeries(high, true);')
        lines.append('   ArraySetAsSeries(low, true);')
        lines.append('   ArraySetAsSeries(close, true);')
        lines.append('   CopyHigh(_Symbol, PERIOD_CURRENT, 0, 3, high);')
        lines.append('   CopyLow(_Symbol, PERIOD_CURRENT, 0, 3, low);')
        lines.append('   CopyClose(_Symbol, PERIOD_CURRENT, 0, 3, close);')
        lines.append('')

        # Call CheckExitSignal with exit indicator
        lines.append('   // Check for NNFX exit signal')
        lines.append('   if(CheckExitSignal(high, low, close, exitSignals, 0, g_entryBar,')
        lines.append('                      g_stopLoss, g_takeProfit2, InpMaxHoldBars,')
        lines.append('                      g_positionDirection, exitReason, exitPrice))')
        lines.append('   {')
        lines.append('      exitSignal = true;')
        lines.append('      string reasonStr = GetExitReasonString(exitReason);')
        lines.append('      Print("Exit signal: ", reasonStr, " at ", exitPrice);')
        lines.append('   }')
    else:
        # No exit indicator - only check SL/TP/max hold
        lines.append('   // No exit indicator configured - only SL/TP/max hold will be checked')
        lines.append('   // Exit conditions will be checked in position management loop')

    return '\n'.join(lines)

def generate_indicator_validation(strategy):
    """Generate MQL5 validation code for indicator handles."""
    lines = []

    def add_validation(prefix, config):
        if not config or not config.get('name'):
            return

        buffer_name = f'g_{prefix.lower()}Buffer'
        buffer_size_name = buffer_name.replace('Buffer', 'Size')

        lines.append(f'   if(ArraySize({buffer_name}) == 0)')
        lines.append(f'      {{')
        lines.append(f'      Print("ERROR: {prefix} indicator buffer is empty");')
        lines.append(f'      return false;')
        lines.append(f'   }}')
        lines.append('')

    add_validation('trigger', strategy.get('trigger'))
    add_validation('confirmation', strategy.get('confirmation'))
    add_validation('baseline', strategy.get('baseline'))
    add_validation('volume', strategy.get('volume'))
    add_validation('exit', strategy.get('exit'))

    return '\n'.join(lines) if lines else '   // No indicator validation needed'


def render_template(template, strategy):
    """
    Render template with strategy-specific values.
    Generates indicator code for subtask-4-2.
    """
    trigger = strategy['trigger']
    confirmation = strategy['confirmation']
    baseline = strategy['baseline']
    volume = strategy['volume']
    exit_ind = strategy.get('exit')

    # Generate magic number
    magic_number = generate_magic_number(
        strategy['symbol'],
        strategy['timeframe'],
        trigger['name']
    )

    # Generate strategy name
    strategy_name = generate_strategy_name(strategy)

    # Generate indicator code
    indicator_params = generate_indicator_params(strategy)
    indicator_handles = generate_indicator_buffers(strategy)
    indicator_init = generate_indicator_init(strategy)
    indicator_validation = generate_indicator_validation(strategy)

    # Generate entry/exit logic code
    entry_logic = generate_entry_logic(strategy)
    exit_logic = generate_exit_logic(strategy)

    # Build replacements dict
    replacements = {
        '{{STRATEGY_NAME}}': strategy_name,
        '{{TRIGGER_NAME}}': trigger['name'],
        '{{CONFIRMATION_NAME}}': confirmation['name'],
        '{{BASELINE_NAME}}': baseline['name'],
        '{{VOLUME_NAME}}': volume['name'],
        '{{EXIT_NAME}}': exit_ind['name'] if exit_ind else 'None',
        '{{MAGIC_NUMBER}}': str(magic_number),
        # Generated indicator code
        '{{INDICATOR_INCLUDES}}': '// No additional includes needed',
        '{{INDICATOR_PARAMS}}': indicator_params,
        '{{INDICATOR_HANDLES}}': indicator_handles,
        '{{INDICATOR_INIT}}': indicator_init,
        '{{INDICATOR_RELEASE}}': '   // Indicator buffers are automatically released',
        '{{INDICATOR_VALIDATION}}': indicator_validation,
        # Generated entry/exit logic
        '{{ENTRY_LOGIC}}': entry_logic,
        '{{EXIT_LOGIC}}': exit_logic,
    }

    # Apply replacements
    result = template
    for placeholder, value in replacements.items():
        result = result.replace(placeholder, value)

    return result

def copy_include_files(output_dir):
    """
    Copy required MQH include files to output directory for MetaEditor compilation.

    Args:
        output_dir: Path object for output directory

    Returns:
        bool: True if all files copied successfully
    """
    try:
        # Get project root and template directory
        project_root = Path(__file__).parent.parent
        template_dir = project_root / 'templates' / 'mql5'

        # Required include files
        include_files = [
            'indicators_library.mqh',
            'nnfx_logic.mqh'
        ]

        # Copy each file
        for filename in include_files:
            src_path = template_dir / filename
            dst_path = output_dir / filename

            if not src_path.exists():
                logger.error(f"Template include file not found: {src_path}")
                return False

            # Copy file (overwrite if exists)
            import shutil
            shutil.copy2(src_path, dst_path)
            logger.info(f"Copied include file: {filename}")

        return True

    except Exception as e:
        logger.error(f"Error copying include files: {e}")
        return False

def export_strategy(strategy, template, output_dir):
    """Export a single strategy to MQ5 file."""
    try:
        # Render template
        ea_code = render_template(template, strategy)

        # Generate filename
        strategy_name = generate_strategy_name(strategy)
        filename = f"{strategy_name}.mq5"
        output_path = output_dir / filename

        # Write file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(ea_code)

        logger.info(f"Generated EA: {filename}")
        return True

    except Exception as e:
        logger.error(f"Error exporting strategy {strategy.get('symbol', 'unknown')}: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(
        description='Export NNFX strategies to MT5 Expert Advisor code'
    )
    parser.add_argument(
        '--input',
        type=str,
        required=True,
        help='Path to strategy JSON file (from StrategyFactory/candidates/ or portfolios/)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='output/exported_eas',
        help='Output directory for generated EA files (default: output/exported_eas)'
    )
    parser.add_argument(
        '--template',
        type=str,
        default='templates/mql5/ea_template.mq5',
        help='Path to EA template file (default: templates/mql5/ea_template.mq5)'
    )
    parser.add_argument(
        '--symbol',
        type=str,
        help='Export only strategies for this symbol (e.g., BTCF26.sim)'
    )
    parser.add_argument(
        '--index',
        type=int,
        help='Export only strategy at this index in the JSON array'
    )

    args = parser.parse_args()

    # Resolve paths
    project_root = Path(__file__).parent.parent
    input_path = project_root / args.input
    template_path = project_root / args.template
    output_dir = project_root / args.output
    output_dir.mkdir(parents=True, exist_ok=True)

    # Copy required include files to output directory
    logger.info("Copying required include files to output directory...")
    if not copy_include_files(output_dir):
        logger.error("Failed to copy include files - EAs may not compile in MetaEditor")
        return
    logger.info("Include files copied successfully")

    # Load template
    logger.info(f"Loading template from {template_path}")
    template = load_template(template_path)
    if template is None:
        return

    # Load strategies
    logger.info(f"Loading strategies from {input_path}")
    data = load_strategies(input_path)
    if data is None:
        return

    # Extract strategies array (handle both formats)
    if 'strategies' in data:
        strategies = data['strategies']
    elif isinstance(data, list):
        strategies = data
    else:
        logger.error("Invalid JSON format: must contain 'strategies' array or be an array")
        return

    logger.info(f"Found {len(strategies)} strategies in file")

    # Filter strategies if requested
    if args.symbol:
        strategies = [s for s in strategies if s['symbol'] == args.symbol]
        logger.info(f"Filtered to {len(strategies)} strategies for symbol {args.symbol}")

    if args.index is not None:
        if 0 <= args.index < len(strategies):
            strategies = [strategies[args.index]]
            logger.info(f"Exporting only strategy at index {args.index}")
        else:
            logger.error(f"Index {args.index} out of range (0-{len(strategies)-1})")
            return

    # Export strategies
    success_count = 0
    for strategy in strategies:
        if export_strategy(strategy, template, output_dir):
            success_count += 1

    logger.info(f"Export complete: {success_count}/{len(strategies)} EAs generated")
    logger.info(f"Output directory: {output_dir}")

if __name__ == "__main__":
    main()
