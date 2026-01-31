
import unittest
import logging
from StrategyFactory.risk.exposure_manager import ExposureManager

class TestExposureManager(unittest.TestCase):
    def setUp(self):
        self.em = ExposureManager(max_risk_per_currency=0.05)
        self.em.reset()

    def test_standard_pair_parsing(self):
        """Test standard 6-char pairs like EURUSD"""
        self.em.register_trade("EURUSD", 0.01)
        self.assertEqual(self.em.current_exposure.get('EUR', 0.0), 0.01)
        self.assertEqual(self.em.current_exposure.get('USD', 0.0), 0.01)

    def test_indices_parsing(self):
        """Test indices like US30 which are < 6 chars"""
        self.em.register_trade("US30", 0.01)
        # We expect correct parsing, not garbage
        self.assertNotIn('US3', self.em.current_exposure, "Should not parse US30 as US3")
        self.assertNotIn('0', self.em.current_exposure, "Should not parse US30 as 0")
        self.assertEqual(self.em.current_exposure.get('US30', 0.0), 0.01)

    def test_commodities_parsing(self):
        """Test commodities like GOLD (4 chars)"""
        self.em.register_trade("GOLD", 0.01)
        self.assertNotIn('GOL', self.em.current_exposure, "Should not parse GOLD as GOL")
        self.assertNotIn('D', self.em.current_exposure, "Should not parse GOLD as D")
        self.assertEqual(self.em.current_exposure.get('GOLD', 0.0), 0.01)

    def test_xauusd_parsing(self):
        """Test XAUUSD (Standard 6 char behavior)"""
        self.em.register_trade("XAUUSD", 0.01)
        self.assertEqual(self.em.current_exposure.get('XAU', 0.0), 0.01)
        self.assertEqual(self.em.current_exposure.get('USD', 0.0), 0.01)

    def test_crypto_parsing(self):
        """Test crypto like BTCUSD (6 chars)"""
        self.em.register_trade("BTCUSD", 0.01)
        self.assertEqual(self.em.current_exposure.get('BTC', 0.0), 0.01)
        # USD exposure is checked independently as the manager is reset for each test.
        self.assertEqual(self.em.current_exposure.get('USD', 0.0), 0.01)

    def test_suffix_stripping(self):
        """Test symbols with suffixes like EURUSD.m"""
        self.em.register_trade("EURUSD.m", 0.01)
        self.assertEqual(self.em.current_exposure.get('EUR', 0.0), 0.01)
        self.assertEqual(self.em.current_exposure.get('USD', 0.0), 0.01)

    def test_long_symbol_parsing(self):
        """Test symbols > 6 chars ending in quote"""
        # E.g. DOGEUSD (7 chars) -> DOGE/USD
        self.em.register_trade("DOGEUSD", 0.01)
        self.assertEqual(self.em.current_exposure.get('DOGE', 0.0), 0.01)
        self.assertEqual(self.em.current_exposure.get('USD', 0.0), 0.01)

if __name__ == "__main__":
    unittest.main()
