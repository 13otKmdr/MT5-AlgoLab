"""
Simple test runner for test_symbol_normalizer.py
Runs tests without requiring pytest framework
"""

import sys
import site
from pathlib import Path

# Add user site-packages to path
user_site = site.getusersitepackages()
if user_site not in sys.path:
    sys.path.insert(0, user_site)

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from DiscoveryEngine.bridge.symbol_normalizer import SymbolNormalizer, get_normalizer
import json
from tempfile import NamedTemporaryFile


def run_test(test_name, test_func):
    """Run a single test and report result"""
    try:
        test_func()
        print(f"✓ {test_name}")
        return True
    except AssertionError as e:
        print(f"✗ {test_name}: {e}")
        return False
    except Exception as e:
        print(f"✗ {test_name}: ERROR - {e}")
        import traceback
        traceback.print_exc()
        return False


# Test setup
test_config = {
    "canonical_symbols": {
        "forex_majors": ["EURUSD", "GBPUSD", "USDJPY"],
        "commodities": ["XAUUSD", "XAGUSD", "USOIL"],
        "indices": ["US30", "US100", "US500"],
        "crypto": ["BTCUSD", "ETHUSD"]
    },
    "broker_variants": {
        "ftmo": {
            "name": "FTMO",
            "description": "FTMO Proprietary Trading",
            "suffix": ".sim",
            "variant_mappings": {
                "EURUSD.sim": "EURUSD",
                "GBPUSD.sim": "GBPUSD",
                "XAUUSD.sim": "XAUUSD",
                "BTCUSD.sim": "BTCUSD"
            }
        },
        "fxpro": {
            "name": "FXPro",
            "description": "FXPro Trading",
            "suffix": "",
            "variant_mappings": {
                "EURUSDm": "EURUSD",
                "GBPUSDm": "GBPUSD",
                "XAUUSDm": "XAUUSD"
            }
        },
        "oanda": {
            "name": "OANDA",
            "description": "OANDA Trading",
            "suffix": "",
            "variant_mappings": {
                "EUR_USD": "EURUSD",
                "GBP_USD": "GBPUSD",
                "XAU_USD": "XAUUSD"
            }
        },
        "futures": {
            "name": "CME Futures",
            "description": "Futures contracts",
            "suffix": "",
            "variant_mappings": {
                "BTCF26": "BTCUSD",
                "XAUG26": "XAUUSD",
                "US500H26": "US500"
            }
        }
    }
}


def setup_normalizer():
    """Create a normalizer with test config"""
    temp_file = NamedTemporaryFile(mode='w', suffix='.json', delete=False)
    json.dump(test_config, temp_file)
    temp_file.close()
    normalizer = SymbolNormalizer(temp_file.name)
    return normalizer, temp_file.name


def cleanup_normalizer(config_path):
    """Clean up temp config file"""
    Path(config_path).unlink(missing_ok=True)


# Test functions
def test_initialization():
    """Verify normalizer initializes correctly with valid config."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer._config is not None
        assert normalizer._config == test_config
        assert len(normalizer._canonical_to_broker_map) > 0
        assert len(normalizer._broker_to_canonical_map) > 0
    finally:
        cleanup_normalizer(config_path)


def test_initialization_missing_file():
    """Verify normalizer handles missing config file gracefully."""
    normalizer = SymbolNormalizer('nonexistent_config.json')
    assert normalizer._config == {}
    assert len(normalizer._canonical_to_broker_map) == 0
    assert len(normalizer._broker_to_canonical_map) == 0


def test_to_canonical_ftmo():
    """Verify conversion of FTMO symbols to canonical."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer.to_canonical('EURUSD.sim') == 'EURUSD'
        assert normalizer.to_canonical('GBPUSD.sim') == 'GBPUSD'
        assert normalizer.to_canonical('XAUUSD.sim') == 'XAUUSD'
        assert normalizer.to_canonical('BTCUSD.sim') == 'BTCUSD'
    finally:
        cleanup_normalizer(config_path)


def test_to_canonical_fxpro():
    """Verify conversion of FXPro symbols to canonical."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer.to_canonical('EURUSDm') == 'EURUSD'
        assert normalizer.to_canonical('GBPUSDm') == 'GBPUSD'
        assert normalizer.to_canonical('XAUUSDm') == 'XAUUSD'
    finally:
        cleanup_normalizer(config_path)


def test_to_canonical_oanda():
    """Verify conversion of OANDA symbols to canonical."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer.to_canonical('EUR_USD') == 'EURUSD'
        assert normalizer.to_canonical('GBP_USD') == 'GBPUSD'
        assert normalizer.to_canonical('XAU_USD') == 'XAUUSD'
    finally:
        cleanup_normalizer(config_path)


def test_to_canonical_futures():
    """Verify conversion of futures symbols to canonical."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer.to_canonical('BTCF26') == 'BTCUSD'
        assert normalizer.to_canonical('XAUG26') == 'XAUUSD'
        assert normalizer.to_canonical('US500H26') == 'US500'
    finally:
        cleanup_normalizer(config_path)


def test_to_canonical_already_canonical():
    """Verify canonical symbols are returned as-is."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer.to_canonical('EURUSD') == 'EURUSD'
        assert normalizer.to_canonical('GBPUSD') == 'GBPUSD'
        assert normalizer.to_canonical('XAUUSD') == 'XAUUSD'
    finally:
        cleanup_normalizer(config_path)


def test_to_canonical_unknown_symbol():
    """Verify unknown symbols are returned as-is."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer.to_canonical('UNKNOWN_SYMBOL') == 'UNKNOWN_SYMBOL'
        assert normalizer.to_canonical('XYZ123') == 'XYZ123'
    finally:
        cleanup_normalizer(config_path)


def test_to_canonical_with_broker_id():
    """Verify conversion with explicit broker ID."""
    normalizer, config_path = setup_normalizer()
    try:
        # FTMO
        assert normalizer.to_canonical('EURUSD.sim', broker_id='ftmo') == 'EURUSD'
        # FXPro
        assert normalizer.to_canonical('EURUSDm', broker_id='fxpro') == 'EURUSD'
        # OANDA
        assert normalizer.to_canonical('EUR_USD', broker_id='oanda') == 'EURUSD'
        # Wrong broker ID - should not find mapping
        result = normalizer.to_canonical('EURUSD.sim', broker_id='fxpro')
        assert result == 'EURUSD.sim'  # No mapping found, returns original
    finally:
        cleanup_normalizer(config_path)


def test_to_canonical_empty_string():
    """Verify empty string is handled gracefully."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer.to_canonical('') == ''
    finally:
        cleanup_normalizer(config_path)


def test_to_canonical_none():
    """Verify None is handled gracefully."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer.to_canonical(None) is None
    finally:
        cleanup_normalizer(config_path)


def test_to_broker_ftmo():
    """Verify conversion from canonical to FTMO symbols."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer.to_broker('EURUSD', broker_id='ftmo') == 'EURUSD.sim'
        assert normalizer.to_broker('GBPUSD', broker_id='ftmo') == 'GBPUSD.sim'
        assert normalizer.to_broker('XAUUSD', broker_id='ftmo') == 'XAUUSD.sim'
    finally:
        cleanup_normalizer(config_path)


def test_to_broker_fxpro():
    """Verify conversion from canonical to FXPro symbols."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer.to_broker('EURUSD', broker_id='fxpro') == 'EURUSDm'
        assert normalizer.to_broker('GBPUSD', broker_id='fxpro') == 'GBPUSDm'
        assert normalizer.to_broker('XAUUSD', broker_id='fxpro') == 'XAUUSDm'
    finally:
        cleanup_normalizer(config_path)


def test_to_broker_oanda():
    """Verify conversion from canonical to OANDA symbols."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer.to_broker('EURUSD', broker_id='oanda') == 'EUR_USD'
        assert normalizer.to_broker('GBPUSD', broker_id='oanda') == 'GBP_USD'
        assert normalizer.to_broker('XAUUSD', broker_id='oanda') == 'XAU_USD'
    finally:
        cleanup_normalizer(config_path)


def test_to_broker_futures():
    """Verify conversion from canonical to futures symbols."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer.to_broker('BTCUSD', broker_id='futures') == 'BTCF26'
        assert normalizer.to_broker('XAUUSD', broker_id='futures') == 'XAUG26'
        assert normalizer.to_broker('US500', broker_id='futures') == 'US500H26'
    finally:
        cleanup_normalizer(config_path)


def test_to_broker_unknown_mapping():
    """Verify symbols without broker mapping return canonical with suffix."""
    normalizer, config_path = setup_normalizer()
    try:
        # USDJPY is in canonical but not in FTMO variant_mappings
        # FTMO has .sim suffix, so it should append it
        result = normalizer.to_broker('USDJPY', broker_id='ftmo')
        assert result == 'USDJPY.sim'
    finally:
        cleanup_normalizer(config_path)


def test_to_broker_unknown_broker():
    """Verify unknown broker returns canonical symbol."""
    normalizer, config_path = setup_normalizer()
    try:
        result = normalizer.to_broker('EURUSD', broker_id='unknown_broker')
        assert result == 'EURUSD'
    finally:
        cleanup_normalizer(config_path)


def test_to_broker_default_broker():
    """Verify default broker is 'ftmo'."""
    normalizer, config_path = setup_normalizer()
    try:
        # Should use FTMO as default
        assert normalizer.to_broker('EURUSD') == 'EURUSD.sim'
    finally:
        cleanup_normalizer(config_path)


def test_to_broker_empty_string():
    """Verify empty string is handled gracefully."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer.to_broker('', broker_id='ftmo') == ''
    finally:
        cleanup_normalizer(config_path)


def test_to_broker_none():
    """Verify None is handled gracefully."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer.to_broker(None, broker_id='ftmo') is None
    finally:
        cleanup_normalizer(config_path)


def test_is_canonical_known_symbols():
    """Verify known canonical symbols are identified correctly."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer._is_canonical('EURUSD') == True
        assert normalizer._is_canonical('GBPUSD') == True
        assert normalizer._is_canonical('XAUUSD') == True
        assert normalizer._is_canonical('BTCUSD') == True
    finally:
        cleanup_normalizer(config_path)


def test_is_canonical_ftmo_suffix():
    """Verify FTMO .sim suffix is identified as non-canonical."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer._is_canonical('EURUSD.sim') == False
        assert normalizer._is_canonical('GBPUSD.sim') == False
    finally:
        cleanup_normalizer(config_path)


def test_is_canonical_fxpro_suffix():
    """Verify FXPro 'm' suffix is identified as non-canonical."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer._is_canonical('EURUSDm') == False
        assert normalizer._is_canonical('GBPUSDm') == False
    finally:
        cleanup_normalizer(config_path)


def test_is_canonical_oanda_format():
    """Verify OANDA underscore format is identified as non-canonical."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer._is_canonical('EUR_USD') == False
        assert normalizer._is_canonical('GBP_USD') == False
    finally:
        cleanup_normalizer(config_path)


def test_is_canonical_futures_codes():
    """Verify futures contract codes are identified as non-canonical."""
    normalizer, config_path = setup_normalizer()
    try:
        assert normalizer._is_canonical('BTCF26') == False
        assert normalizer._is_canonical('XAUG26') == False
        assert normalizer._is_canonical('US500H26') == False
    finally:
        cleanup_normalizer(config_path)


def test_get_canonical_symbols_forex():
    """Verify getting forex major symbols."""
    normalizer, config_path = setup_normalizer()
    try:
        symbols = normalizer.get_canonical_symbols('forex_majors')
        assert 'EURUSD' in symbols
        assert 'GBPUSD' in symbols
        assert 'USDJPY' in symbols
        assert len(symbols) == 3
    finally:
        cleanup_normalizer(config_path)


def test_get_canonical_symbols_commodities():
    """Verify getting commodity symbols."""
    normalizer, config_path = setup_normalizer()
    try:
        symbols = normalizer.get_canonical_symbols('commodities')
        assert 'XAUUSD' in symbols
        assert 'XAGUSD' in symbols
        assert 'USOIL' in symbols
    finally:
        cleanup_normalizer(config_path)


def test_get_canonical_symbols_unknown_category():
    """Verify unknown category returns empty list."""
    normalizer, config_path = setup_normalizer()
    try:
        symbols = normalizer.get_canonical_symbols('unknown_category')
        assert symbols == []
    finally:
        cleanup_normalizer(config_path)


def test_get_supported_brokers():
    """Verify getting list of supported brokers."""
    normalizer, config_path = setup_normalizer()
    try:
        brokers = normalizer.get_supported_brokers()
        assert 'ftmo' in brokers
        assert 'fxpro' in brokers
        assert 'oanda' in brokers
        assert 'futures' in brokers
        assert len(brokers) == 4
    finally:
        cleanup_normalizer(config_path)


def test_get_broker_info_ftmo():
    """Verify getting FTMO broker info."""
    normalizer, config_path = setup_normalizer()
    try:
        info = normalizer.get_broker_info('ftmo')
        assert info is not None
        assert info['id'] == 'ftmo'
        assert info['name'] == 'FTMO'
        assert info['suffix'] == '.sim'
        assert info['variant_count'] == 4
    finally:
        cleanup_normalizer(config_path)


def test_get_broker_info_unknown():
    """Verify getting info for unknown broker returns None."""
    normalizer, config_path = setup_normalizer()
    try:
        info = normalizer.get_broker_info('unknown_broker')
        assert info is None
    finally:
        cleanup_normalizer(config_path)


def test_roundtrip_conversion():
    """Verify roundtrip conversion maintains symbol identity."""
    normalizer, config_path = setup_normalizer()
    try:
        test_symbols = ['EURUSD', 'GBPUSD', 'XAUUSD', 'BTCUSD']

        for canonical in test_symbols:
            # Convert to broker and back
            ftmo_symbol = normalizer.to_broker(canonical, broker_id='ftmo')
            back_to_canonical = normalizer.to_canonical(ftmo_symbol)
            assert back_to_canonical == canonical

            # Try with FXPro
            fxpro_symbol = normalizer.to_broker(canonical, broker_id='fxpro')
            back_to_canonical = normalizer.to_canonical(fxpro_symbol)
            assert back_to_canonical == canonical
    finally:
        cleanup_normalizer(config_path)


def test_multiple_broker_search():
    """Verify to_canonical searches all brokers when broker_id is None."""
    normalizer, config_path = setup_normalizer()
    try:
        # These symbols should be found across different brokers
        assert normalizer.to_canonical('EURUSD.sim') == 'EURUSD'
        assert normalizer.to_canonical('EURUSDm') == 'EURUSD'
        assert normalizer.to_canonical('EUR_USD') == 'EURUSD'
    finally:
        cleanup_normalizer(config_path)


def main():
    """Run all tests and report results"""
    print("=" * 70)
    print("Symbol Normalizer Tests")
    print("=" * 70)
    print()

    tests = [
        ("Initialization with valid config", test_initialization),
        ("Initialization with missing file", test_initialization_missing_file),
        ("to_canonical: FTMO symbols", test_to_canonical_ftmo),
        ("to_canonical: FXPro symbols", test_to_canonical_fxpro),
        ("to_canonical: OANDA symbols", test_to_canonical_oanda),
        ("to_canonical: Futures symbols", test_to_canonical_futures),
        ("to_canonical: Already canonical", test_to_canonical_already_canonical),
        ("to_canonical: Unknown symbol", test_to_canonical_unknown_symbol),
        ("to_canonical: With broker ID", test_to_canonical_with_broker_id),
        ("to_canonical: Empty string", test_to_canonical_empty_string),
        ("to_canonical: None value", test_to_canonical_none),
        ("to_broker: FTMO symbols", test_to_broker_ftmo),
        ("to_broker: FXPro symbols", test_to_broker_fxpro),
        ("to_broker: OANDA symbols", test_to_broker_oanda),
        ("to_broker: Futures symbols", test_to_broker_futures),
        ("to_broker: Unknown mapping", test_to_broker_unknown_mapping),
        ("to_broker: Unknown broker", test_to_broker_unknown_broker),
        ("to_broker: Default broker", test_to_broker_default_broker),
        ("to_broker: Empty string", test_to_broker_empty_string),
        ("to_broker: None value", test_to_broker_none),
        ("_is_canonical: Known symbols", test_is_canonical_known_symbols),
        ("_is_canonical: FTMO suffix", test_is_canonical_ftmo_suffix),
        ("_is_canonical: FXPro suffix", test_is_canonical_fxpro_suffix),
        ("_is_canonical: OANDA format", test_is_canonical_oanda_format),
        ("_is_canonical: Futures codes", test_is_canonical_futures_codes),
        ("get_canonical_symbols: Forex", test_get_canonical_symbols_forex),
        ("get_canonical_symbols: Commodities", test_get_canonical_symbols_commodities),
        ("get_canonical_symbols: Unknown category", test_get_canonical_symbols_unknown_category),
        ("get_supported_brokers", test_get_supported_brokers),
        ("get_broker_info: FTMO", test_get_broker_info_ftmo),
        ("get_broker_info: Unknown", test_get_broker_info_unknown),
        ("Roundtrip conversion", test_roundtrip_conversion),
        ("Multiple broker search", test_multiple_broker_search),
    ]

    passed = 0
    failed = 0

    for test_name, test_func in tests:
        if run_test(test_name, test_func):
            passed += 1
        else:
            failed += 1

    print()
    print("=" * 70)
    print(f"Results: {passed} passed, {failed} failed out of {len(tests)} tests")
    print("=" * 70)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
