"""
Unit tests for SymbolNormalizer.

Tests symbol conversion between broker-specific and canonical names.
"""

import json
import pytest
from pathlib import Path
from tempfile import NamedTemporaryFile

from DiscoveryEngine.bridge.symbol_normalizer import SymbolNormalizer, get_normalizer


class TestSymbolNormalizer:
    """Test suite for SymbolNormalizer class."""

    def setup_method(self):
        """Create a temporary config file for testing."""
        self.test_config = {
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

        # Create temporary config file
        self.temp_file = NamedTemporaryFile(mode='w', suffix='.json', delete=False)
        json.dump(self.test_config, self.temp_file)
        self.temp_file.close()

        self.config_path = self.temp_file.name
        self.normalizer = SymbolNormalizer(self.config_path)

    def teardown_method(self):
        """Clean up temporary config file."""
        Path(self.config_path).unlink(missing_ok=True)

    def test_initialization(self):
        """Verify normalizer initializes correctly with valid config."""
        assert self.normalizer._config is not None
        assert self.normalizer._config == self.test_config
        assert len(self.normalizer._canonical_to_broker_map) > 0
        assert len(self.normalizer._broker_to_canonical_map) > 0

    def test_initialization_missing_file(self):
        """Verify normalizer handles missing config file gracefully."""
        normalizer = SymbolNormalizer('nonexistent_config.json')
        assert normalizer._config == {}
        assert len(normalizer._canonical_to_broker_map) == 0
        assert len(normalizer._broker_to_canonical_map) == 0

    def test_to_canonical_ftmo(self):
        """Verify conversion of FTMO symbols to canonical."""
        assert self.normalizer.to_canonical('EURUSD.sim') == 'EURUSD'
        assert self.normalizer.to_canonical('GBPUSD.sim') == 'GBPUSD'
        assert self.normalizer.to_canonical('XAUUSD.sim') == 'XAUUSD'
        assert self.normalizer.to_canonical('BTCUSD.sim') == 'BTCUSD'

    def test_to_canonical_fxpro(self):
        """Verify conversion of FXPro symbols to canonical."""
        assert self.normalizer.to_canonical('EURUSDm') == 'EURUSD'
        assert self.normalizer.to_canonical('GBPUSDm') == 'GBPUSD'
        assert self.normalizer.to_canonical('XAUUSDm') == 'XAUUSD'

    def test_to_canonical_oanda(self):
        """Verify conversion of OANDA symbols to canonical."""
        assert self.normalizer.to_canonical('EUR_USD') == 'EURUSD'
        assert self.normalizer.to_canonical('GBP_USD') == 'GBPUSD'
        assert self.normalizer.to_canonical('XAU_USD') == 'XAUUSD'

    def test_to_canonical_futures(self):
        """Verify conversion of futures symbols to canonical."""
        assert self.normalizer.to_canonical('BTCF26') == 'BTCUSD'
        assert self.normalizer.to_canonical('XAUG26') == 'XAUUSD'
        assert self.normalizer.to_canonical('US500H26') == 'US500'

    def test_to_canonical_already_canonical(self):
        """Verify canonical symbols are returned as-is."""
        assert self.normalizer.to_canonical('EURUSD') == 'EURUSD'
        assert self.normalizer.to_canonical('GBPUSD') == 'GBPUSD'
        assert self.normalizer.to_canonical('XAUUSD') == 'XAUUSD'

    def test_to_canonical_unknown_symbol(self):
        """Verify unknown symbols are returned as-is."""
        assert self.normalizer.to_canonical('UNKNOWN_SYMBOL') == 'UNKNOWN_SYMBOL'
        assert self.normalizer.to_canonical('XYZ123') == 'XYZ123'

    def test_to_canonical_with_broker_id(self):
        """Verify conversion with explicit broker ID."""
        # FTMO
        assert self.normalizer.to_canonical('EURUSD.sim', broker_id='ftmo') == 'EURUSD'

        # FXPro
        assert self.normalizer.to_canonical('EURUSDm', broker_id='fxpro') == 'EURUSD'

        # OANDA
        assert self.normalizer.to_canonical('EUR_USD', broker_id='oanda') == 'EURUSD'

        # Wrong broker ID - should not find mapping
        result = self.normalizer.to_canonical('EURUSD.sim', broker_id='fxpro')
        assert result == 'EURUSD.sim'  # No mapping found, returns original

    def test_to_canonical_empty_string(self):
        """Verify empty string is handled gracefully."""
        assert self.normalizer.to_canonical('') == ''

    def test_to_canonical_none(self):
        """Verify None is handled gracefully."""
        assert self.normalizer.to_canonical(None) is None

    def test_to_broker_ftmo(self):
        """Verify conversion from canonical to FTMO symbols."""
        assert self.normalizer.to_broker('EURUSD', broker_id='ftmo') == 'EURUSD.sim'
        assert self.normalizer.to_broker('GBPUSD', broker_id='ftmo') == 'GBPUSD.sim'
        assert self.normalizer.to_broker('XAUUSD', broker_id='ftmo') == 'XAUUSD.sim'

    def test_to_broker_fxpro(self):
        """Verify conversion from canonical to FXPro symbols."""
        assert self.normalizer.to_broker('EURUSD', broker_id='fxpro') == 'EURUSDm'
        assert self.normalizer.to_broker('GBPUSD', broker_id='fxpro') == 'GBPUSDm'
        assert self.normalizer.to_broker('XAUUSD', broker_id='fxpro') == 'XAUUSDm'

    def test_to_broker_oanda(self):
        """Verify conversion from canonical to OANDA symbols."""
        assert self.normalizer.to_broker('EURUSD', broker_id='oanda') == 'EUR_USD'
        assert self.normalizer.to_broker('GBPUSD', broker_id='oanda') == 'GBP_USD'
        assert self.normalizer.to_broker('XAUUSD', broker_id='oanda') == 'XAU_USD'

    def test_to_broker_futures(self):
        """Verify conversion from canonical to futures symbols."""
        assert self.normalizer.to_broker('BTCUSD', broker_id='futures') == 'BTCF26'
        assert self.normalizer.to_broker('XAUUSD', broker_id='futures') == 'XAUG26'
        assert self.normalizer.to_broker('US500', broker_id='futures') == 'US500H26'

    def test_to_broker_unknown_mapping(self):
        """Verify symbols without broker mapping return canonical with suffix."""
        # USDJPY is in canonical but not in FTMO variant_mappings
        # FTMO has .sim suffix, so it should append it
        result = self.normalizer.to_broker('USDJPY', broker_id='ftmo')
        assert result == 'USDJPY.sim'

    def test_to_broker_unknown_broker(self):
        """Verify unknown broker returns canonical symbol."""
        result = self.normalizer.to_broker('EURUSD', broker_id='unknown_broker')
        assert result == 'EURUSD'

    def test_to_broker_default_broker(self):
        """Verify default broker is 'ftmo'."""
        # Should use FTMO as default
        assert self.normalizer.to_broker('EURUSD') == 'EURUSD.sim'

    def test_to_broker_empty_string(self):
        """Verify empty string is handled gracefully."""
        assert self.normalizer.to_broker('', broker_id='ftmo') == ''

    def test_to_broker_none(self):
        """Verify None is handled gracefully."""
        assert self.normalizer.to_broker(None, broker_id='ftmo') is None

    def test_is_canonical_known_symbols(self):
        """Verify known canonical symbols are identified correctly."""
        assert self.normalizer._is_canonical('EURUSD') == True
        assert self.normalizer._is_canonical('GBPUSD') == True
        assert self.normalizer._is_canonical('XAUUSD') == True
        assert self.normalizer._is_canonical('BTCUSD') == True

    def test_is_canonical_ftmo_suffix(self):
        """Verify FTMO .sim suffix is identified as non-canonical."""
        assert self.normalizer._is_canonical('EURUSD.sim') == False
        assert self.normalizer._is_canonical('GBPUSD.sim') == False

    def test_is_canonical_fxpro_suffix(self):
        """Verify FXPro 'm' suffix is identified as non-canonical."""
        assert self.normalizer._is_canonical('EURUSDm') == False
        assert self.normalizer._is_canonical('GBPUSDm') == False

    def test_is_canonical_oanda_format(self):
        """Verify OANDA underscore format is identified as non-canonical."""
        assert self.normalizer._is_canonical('EUR_USD') == False
        assert self.normalizer._is_canonical('GBP_USD') == False

    def test_is_canonical_futures_codes(self):
        """Verify futures contract codes are identified as non-canonical."""
        assert self.normalizer._is_canonical('BTCF26') == False
        assert self.normalizer._is_canonical('XAUG26') == False
        assert self.normalizer._is_canonical('US500H26') == False

    def test_get_canonical_symbols_forex(self):
        """Verify getting forex major symbols."""
        symbols = self.normalizer.get_canonical_symbols('forex_majors')
        assert 'EURUSD' in symbols
        assert 'GBPUSD' in symbols
        assert 'USDJPY' in symbols
        assert len(symbols) == 3

    def test_get_canonical_symbols_commodities(self):
        """Verify getting commodity symbols."""
        symbols = self.normalizer.get_canonical_symbols('commodities')
        assert 'XAUUSD' in symbols
        assert 'XAGUSD' in symbols
        assert 'USOIL' in symbols

    def test_get_canonical_symbols_unknown_category(self):
        """Verify unknown category returns empty list."""
        symbols = self.normalizer.get_canonical_symbols('unknown_category')
        assert symbols == []

    def test_get_canonical_symbols_no_config(self):
        """Verify get_canonical_symbols handles missing config."""
        normalizer = SymbolNormalizer('nonexistent.json')
        symbols = normalizer.get_canonical_symbols('forex_majors')
        assert symbols == []

    def test_get_supported_brokers(self):
        """Verify getting list of supported brokers."""
        brokers = self.normalizer.get_supported_brokers()
        assert 'ftmo' in brokers
        assert 'fxpro' in brokers
        assert 'oanda' in brokers
        assert 'futures' in brokers
        assert len(brokers) == 4

    def test_get_supported_brokers_no_config(self):
        """Verify get_supported_brokers handles missing config."""
        normalizer = SymbolNormalizer('nonexistent.json')
        brokers = normalizer.get_supported_brokers()
        assert brokers == []

    def test_get_broker_info_ftmo(self):
        """Verify getting FTMO broker info."""
        info = self.normalizer.get_broker_info('ftmo')
        assert info is not None
        assert info['id'] == 'ftmo'
        assert info['name'] == 'FTMO'
        assert info['suffix'] == '.sim'
        assert info['variant_count'] == 4

    def test_get_broker_info_fxpro(self):
        """Verify getting FXPro broker info."""
        info = self.normalizer.get_broker_info('fxpro')
        assert info is not None
        assert info['id'] == 'fxpro'
        assert info['name'] == 'FXPro'
        assert info['variant_count'] == 3

    def test_get_broker_info_unknown(self):
        """Verify getting info for unknown broker returns None."""
        info = self.normalizer.get_broker_info('unknown_broker')
        assert info is None

    def test_get_broker_info_no_config(self):
        """Verify get_broker_info handles missing config."""
        normalizer = SymbolNormalizer('nonexistent.json')
        info = normalizer.get_broker_info('ftmo')
        assert info is None

    def test_reload_config(self):
        """Verify config reload clears and rebuilds maps."""
        # Modify the config file
        new_config = self.test_config.copy()
        new_config['broker_variants']['new_broker'] = {
            "name": "New Broker",
            "description": "Test",
            "suffix": "",
            "variant_mappings": {"TEST": "TEST"}
        }

        with open(self.config_path, 'w') as f:
            json.dump(new_config, f)

        # Reload
        self.normalizer.reload_config()

        # Verify new broker is loaded
        brokers = self.normalizer.get_supported_brokers()
        assert 'new_broker' in brokers

    def test_roundtrip_conversion(self):
        """Verify roundtrip conversion maintains symbol identity."""
        test_symbols = ['EURUSD', 'GBPUSD', 'XAUUSD', 'BTCUSD']

        for canonical in test_symbols:
            # Convert to broker and back
            ftmo_symbol = self.normalizer.to_broker(canonical, broker_id='ftmo')
            back_to_canonical = self.normalizer.to_canonical(ftmo_symbol)
            assert back_to_canonical == canonical

            # Try with FXPro
            fxpro_symbol = self.normalizer.to_broker(canonical, broker_id='fxpro')
            back_to_canonical = self.normalizer.to_canonical(fxpro_symbol)
            assert back_to_canonical == canonical

    def test_broker_suffix_application(self):
        """Verify broker suffix is applied when no direct mapping exists."""
        # USDJPY is canonical but not in FTMO variant_mappings
        # FTMO has .sim suffix
        result = self.normalizer.to_broker('USDJPY', broker_id='ftmo')
        assert result == 'USDJPY.sim'

    def test_multiple_broker_search(self):
        """Verify to_canonical searches all brokers when broker_id is None."""
        # These symbols should be found across different brokers
        assert self.normalizer.to_canonical('EURUSD.sim') == 'EURUSD'
        assert self.normalizer.to_canonical('EURUSDm') == 'EURUSD'
        assert self.normalizer.to_canonical('EUR_USD') == 'EURUSD'


class TestGlobalNormalizer:
    """Test suite for global normalizer singleton."""

    def test_get_normalizer_singleton(self):
        """Verify get_normalizer returns singleton instance."""
        normalizer1 = get_normalizer()
        normalizer2 = get_normalizer()
        assert normalizer1 is normalizer2

    def test_get_normalizer_returns_instance(self):
        """Verify get_normalizer returns SymbolNormalizer instance."""
        normalizer = get_normalizer()
        assert isinstance(normalizer, SymbolNormalizer)
