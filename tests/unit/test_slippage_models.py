"""
Unit tests for slippage model classes.

Tests all slippage model implementations including:
- SlippageModel (base abstract class)
- FixedSlippageModel
- VolatilitySlippageModel
- SessionSlippageModel
- create_slippage_model factory function
"""
import unittest
from datetime import datetime
from StrategyFactory.backtesting.slippage_models import (
    SlippageModel,
    FixedSlippageModel,
    VolatilitySlippageModel,
    SessionSlippageModel,
    create_slippage_model
)


class TestSlippageModelBase(unittest.TestCase):
    """Test the base SlippageModel abstract class"""

    def test_cannot_instantiate_base_class(self):
        """Test that SlippageModel cannot be instantiated directly"""
        with self.assertRaises(TypeError):
            # Cannot instantiate abstract class
            SlippageModel()

    def test_base_class_has_abstract_method(self):
        """Test that calculate_slippage is abstract"""
        self.assertTrue(hasattr(SlippageModel, 'calculate_slippage'))

    def test_base_class_has_repr(self):
        """Test that base class has __repr__ method"""
        self.assertTrue(hasattr(SlippageModel, '__repr__'))


class TestFixedSlippageModel(unittest.TestCase):
    """Test FixedSlippageModel implementation"""

    def setUp(self):
        """Set up test fixtures"""
        self.model_default = FixedSlippageModel()
        self.model_1pip = FixedSlippageModel(fixed_pips=1.0)
        self.model_zero = FixedSlippageModel(fixed_pips=0.0)

    def test_initialization_default(self):
        """Test initialization with default parameters"""
        self.assertEqual(self.model_default.fixed_pips, 0.5)

    def test_initialization_custom(self):
        """Test initialization with custom fixed_pips"""
        self.assertEqual(self.model_1pip.fixed_pips, 1.0)

    def test_initialization_zero_slippage(self):
        """Test initialization with zero slippage"""
        self.assertEqual(self.model_zero.fixed_pips, 0.0)

    def test_initialization_negative_pips_raises_error(self):
        """Test that negative fixed_pips raises ValueError"""
        with self.assertRaises(ValueError) as context:
            FixedSlippageModel(fixed_pips=-0.5)
        self.assertIn("non-negative", str(context.exception))
        self.assertIn("-0.5", str(context.exception))

    def test_calculate_slippage_returns_fixed_value(self):
        """Test that calculate_slippage always returns fixed_pips"""
        result = self.model_1pip.calculate_slippage(
            entry_price=1.1000,
            atr=None,
            timestamp=None
        )
        self.assertEqual(result, 1.0)

    def test_calculate_slippage_ignores_entry_price(self):
        """Test that calculate_slippage ignores entry_price parameter"""
        price1 = 1.1000
        price2 = 1.2000
        result1 = self.model_default.calculate_slippage(price1, None, None)
        result2 = self.model_default.calculate_slippage(price2, None, None)
        self.assertEqual(result1, result2)

    def test_calculate_slippage_ignores_atr(self):
        """Test that calculate_slippage ignores atr parameter"""
        result1 = self.model_default.calculate_slippage(1.1000, None, None)
        result2 = self.model_default.calculate_slippage(1.1000, 0.001, None)
        self.assertEqual(result1, result2)

    def test_calculate_slippage_ignores_timestamp(self):
        """Test that calculate_slippage ignores timestamp parameter"""
        ts1 = datetime(2024, 1, 15, 10, 0)
        ts2 = datetime(2024, 1, 15, 14, 30)
        result1 = self.model_default.calculate_slippage(1.1000, None, ts1)
        result2 = self.model_default.calculate_slippage(1.1000, None, ts2)
        self.assertEqual(result1, result2)

    def test_repr(self):
        """Test string representation"""
        result = repr(self.model_1pip)
        self.assertIn("FixedSlippageModel", result)
        self.assertIn("fixed_pips=1.0", result)


class TestVolatilitySlippageModel(unittest.TestCase):
    """Test VolatilitySlippageModel implementation"""

    def setUp(self):
        """Set up test fixtures"""
        self.model_default = VolatilitySlippageModel()
        self.model_custom = VolatilitySlippageModel(atr_multiplier=0.15)

    def test_initialization_default(self):
        """Test initialization with default parameters"""
        self.assertEqual(self.model_default.atr_multiplier, 0.1)

    def test_initialization_custom(self):
        """Test initialization with custom atr_multiplier"""
        self.assertEqual(self.model_custom.atr_multiplier, 0.15)

    def test_initialization_negative_multiplier_raises_error(self):
        """Test that negative atr_multiplier raises ValueError"""
        with self.assertRaises(ValueError) as context:
            VolatilitySlippageModel(atr_multiplier=-0.1)
        self.assertIn("non-negative", str(context.exception))
        self.assertIn("-0.1", str(context.exception))

    def test_calculate_slippage_with_atr(self):
        """Test calculate_slippage with ATR provided"""
        atr = 0.0010
        result = self.model_default.calculate_slippage(
            entry_price=1.1000,
            atr=atr,
            timestamp=None
        )
        expected = atr * 0.1
        self.assertAlmostEqual(result, expected, places=6)

    def test_calculate_slippage_scales_with_atr(self):
        """Test that slippage scales proportionally with ATR"""
        atr_low = 0.0005
        atr_high = 0.0020
        result_low = self.model_default.calculate_slippage(1.1000, atr_low, None)
        result_high = self.model_default.calculate_slippage(1.1000, atr_high, None)
        # High ATR should produce 4x the slippage
        self.assertAlmostEqual(result_high / result_low, 4.0, places=1)

    def test_calculate_slippage_missing_atr_raises_error(self):
        """Test that missing atr parameter raises ValueError"""
        with self.assertRaises(ValueError) as context:
            self.model_default.calculate_slippage(
                entry_price=1.1000,
                atr=None,
                timestamp=None
            )
        self.assertIn("requires atr parameter", str(context.exception))

    def test_calculate_slippage_negative_atr_raises_error(self):
        """Test that negative atr raises ValueError"""
        with self.assertRaises(ValueError) as context:
            self.model_default.calculate_slippage(
                entry_price=1.1000,
                atr=-0.001,
                timestamp=None
            )
        self.assertIn("non-negative", str(context.exception))
        self.assertIn("-0.001", str(context.exception))

    def test_calculate_slippage_ignores_entry_price(self):
        """Test that calculate_slippage ignores entry_price parameter"""
        atr = 0.001
        result1 = self.model_default.calculate_slippage(1.1000, atr, None)
        result2 = self.model_default.calculate_slippage(1.2000, atr, None)
        self.assertEqual(result1, result2)

    def test_calculate_slippage_ignores_timestamp(self):
        """Test that calculate_slippage ignores timestamp parameter"""
        atr = 0.001
        ts1 = datetime(2024, 1, 15, 10, 0)
        ts2 = datetime(2024, 1, 15, 14, 30)
        result1 = self.model_default.calculate_slippage(1.1000, atr, ts1)
        result2 = self.model_default.calculate_slippage(1.1000, atr, ts2)
        self.assertEqual(result1, result2)

    def test_repr(self):
        """Test string representation"""
        result = repr(self.model_custom)
        self.assertIn("VolatilitySlippageModel", result)
        self.assertIn("atr_multiplier=0.15", result)


class TestSessionSlippageModel(unittest.TestCase):
    """Test SessionSlippageModel implementation"""

    def setUp(self):
        """Set up test fixtures"""
        self.model_default = SessionSlippageModel()
        self.model_custom = SessionSlippageModel(
            asian_pips=0.3,
            london_pips=0.6,
            ny_pips=0.8,
            overlap_pips=1.2
        )

    def test_initialization_default(self):
        """Test initialization with default parameters"""
        self.assertEqual(self.model_default.asian_pips, 0.2)
        self.assertEqual(self.model_default.london_pips, 0.5)
        self.assertEqual(self.model_default.ny_pips, 0.7)
        self.assertEqual(self.model_default.overlap_pips, 1.0)

    def test_initialization_custom(self):
        """Test initialization with custom parameters"""
        self.assertEqual(self.model_custom.asian_pips, 0.3)
        self.assertEqual(self.model_custom.london_pips, 0.6)
        self.assertEqual(self.model_custom.ny_pips, 0.8)
        self.assertEqual(self.model_custom.overlap_pips, 1.2)

    def test_initialization_negative_asian_raises_error(self):
        """Test that negative asian_pips raises ValueError"""
        with self.assertRaises(ValueError) as context:
            SessionSlippageModel(asian_pips=-0.1)
        self.assertIn("non-negative", str(context.exception))

    def test_initialization_negative_london_raises_error(self):
        """Test that negative london_pips raises ValueError"""
        with self.assertRaises(ValueError) as context:
            SessionSlippageModel(london_pips=-0.1)
        self.assertIn("non-negative", str(context.exception))

    def test_initialization_negative_ny_raises_error(self):
        """Test that negative ny_pips raises ValueError"""
        with self.assertRaises(ValueError) as context:
            SessionSlippageModel(ny_pips=-0.1)
        self.assertIn("non-negative", str(context.exception))

    def test_initialization_negative_overlap_raises_error(self):
        """Test that negative overlap_pips raises ValueError"""
        with self.assertRaises(ValueError) as context:
            SessionSlippageModel(overlap_pips=-0.1)
        self.assertIn("non-negative", str(context.exception))

    def test_get_session_asian(self):
        """Test session detection for Asian session (00:00-08:00)"""
        ts = datetime(2024, 1, 15, 3, 0)  # 3 AM UTC
        session = self.model_default._get_session(ts)
        self.assertEqual(session, 'asian')

    def test_get_session_london(self):
        """Test session detection for London session (08:00-16:00)"""
        ts = datetime(2024, 1, 15, 10, 0)  # 10 AM UTC
        session = self.model_default._get_session(ts)
        self.assertEqual(session, 'london')

    def test_get_session_ny(self):
        """Test session detection for New York session (16:00-21:00)"""
        ts = datetime(2024, 1, 15, 18, 0)  # 6 PM UTC
        session = self.model_default._get_session(ts)
        self.assertEqual(session, 'ny')

    def test_get_session_overlap(self):
        """Test session detection for London-NY overlap (13:00-16:00)"""
        ts = datetime(2024, 1, 15, 14, 0)  # 2 PM UTC
        session = self.model_default._get_session(ts)
        self.assertEqual(session, 'overlap')

    def test_get_session_off_hours(self):
        """Test session detection for off-hours (21:00-00:00)"""
        ts = datetime(2024, 1, 15, 22, 0)  # 10 PM UTC
        session = self.model_default._get_session(ts)
        self.assertEqual(session, 'off_hours')

    def test_calculate_slippage_asian_session(self):
        """Test slippage calculation during Asian session"""
        ts = datetime(2024, 1, 15, 3, 0)  # 3 AM UTC
        result = self.model_default.calculate_slippage(1.1000, None, ts)
        self.assertEqual(result, 0.2)  # Default asian_pips

    def test_calculate_slippage_london_session(self):
        """Test slippage calculation during London session"""
        ts = datetime(2024, 1, 15, 10, 0)  # 10 AM UTC
        result = self.model_default.calculate_slippage(1.1000, None, ts)
        self.assertEqual(result, 0.5)  # Default london_pips

    def test_calculate_slippage_ny_session(self):
        """Test slippage calculation during NY session"""
        ts = datetime(2024, 1, 15, 18, 0)  # 6 PM UTC
        result = self.model_default.calculate_slippage(1.1000, None, ts)
        self.assertEqual(result, 0.7)  # Default ny_pips

    def test_calculate_slippage_overlap_session(self):
        """Test slippage calculation during overlap session"""
        ts = datetime(2024, 1, 15, 14, 0)  # 2 PM UTC
        result = self.model_default.calculate_slippage(1.1000, None, ts)
        self.assertEqual(result, 1.0)  # Default overlap_pips

    def test_calculate_slippage_off_hours(self):
        """Test slippage calculation during off-hours (uses asian_pips)"""
        ts = datetime(2024, 1, 15, 22, 0)  # 10 PM UTC
        result = self.model_default.calculate_slippage(1.1000, None, ts)
        self.assertEqual(result, 0.2)  # Uses asian_pips as default

    def test_calculate_slippage_custom_values(self):
        """Test slippage calculation with custom values"""
        ts_london = datetime(2024, 1, 15, 10, 0)  # 10 AM UTC
        result = self.model_custom.calculate_slippage(1.1000, None, ts_london)
        self.assertEqual(result, 0.6)  # Custom london_pips

    def test_calculate_slippage_missing_timestamp_raises_error(self):
        """Test that missing timestamp parameter raises ValueError"""
        with self.assertRaises(ValueError) as context:
            self.model_default.calculate_slippage(
                entry_price=1.1000,
                atr=None,
                timestamp=None
            )
        self.assertIn("requires timestamp parameter", str(context.exception))

    def test_calculate_slippage_ignores_entry_price(self):
        """Test that calculate_slippage ignores entry_price parameter"""
        ts = datetime(2024, 1, 15, 10, 0)
        result1 = self.model_default.calculate_slippage(1.1000, None, ts)
        result2 = self.model_default.calculate_slippage(1.2000, None, ts)
        self.assertEqual(result1, result2)

    def test_calculate_slippage_ignores_atr(self):
        """Test that calculate_slippage ignores atr parameter"""
        ts = datetime(2024, 1, 15, 10, 0)
        result1 = self.model_default.calculate_slippage(1.1000, None, ts)
        result2 = self.model_default.calculate_slippage(1.1000, 0.001, ts)
        self.assertEqual(result1, result2)

    def test_session_boundary_hours(self):
        """Test session detection at boundary hours"""
        # Test at exact hour boundaries
        ts_asian_start = datetime(2024, 1, 15, 0, 0)  # 00:00
        ts_asian_end = datetime(2024, 1, 15, 7, 59)  # 07:59
        ts_london_start = datetime(2024, 1, 15, 8, 0)  # 08:00
        ts_overlap_start = datetime(2024, 1, 15, 13, 0)  # 13:00
        ts_ny_start = datetime(2024, 1, 15, 16, 0)  # 16:00

        self.assertEqual(self.model_default._get_session(ts_asian_start), 'asian')
        self.assertEqual(self.model_default._get_session(ts_asian_end), 'asian')
        self.assertEqual(self.model_default._get_session(ts_london_start), 'london')
        self.assertEqual(self.model_default._get_session(ts_overlap_start), 'overlap')
        self.assertEqual(self.model_default._get_session(ts_ny_start), 'ny')

    def test_repr(self):
        """Test string representation"""
        result = repr(self.model_custom)
        self.assertIn("SessionSlippageModel", result)
        self.assertIn("asian_pips=0.3", result)
        self.assertIn("london_pips=0.6", result)
        self.assertIn("ny_pips=0.8", result)
        self.assertIn("overlap_pips=1.2", result)


class TestCreateSlippageModel(unittest.TestCase):
    """Test create_slippage_model factory function"""

    def test_create_fixed_model_default(self):
        """Test creating fixed model with default parameters"""
        config = {'model': 'fixed'}
        model = create_slippage_model(config)
        self.assertIsInstance(model, FixedSlippageModel)
        self.assertEqual(model.fixed_pips, 0.5)

    def test_create_fixed_model_custom(self):
        """Test creating fixed model with custom parameters"""
        config = {'model': 'fixed', 'fixed_pips': 0.8}
        model = create_slippage_model(config)
        self.assertIsInstance(model, FixedSlippageModel)
        self.assertEqual(model.fixed_pips, 0.8)

    def test_create_volatility_model_default(self):
        """Test creating volatility model with default parameters"""
        config = {'model': 'volatility'}
        model = create_slippage_model(config)
        self.assertIsInstance(model, VolatilitySlippageModel)
        self.assertEqual(model.atr_multiplier, 0.1)

    def test_create_volatility_model_custom(self):
        """Test creating volatility model with custom parameters"""
        config = {'model': 'volatility', 'atr_multiplier': 0.2}
        model = create_slippage_model(config)
        self.assertIsInstance(model, VolatilitySlippageModel)
        self.assertEqual(model.atr_multiplier, 0.2)

    def test_create_session_model_default(self):
        """Test creating session model with default parameters"""
        config = {'model': 'session'}
        model = create_slippage_model(config)
        self.assertIsInstance(model, SessionSlippageModel)
        self.assertEqual(model.asian_pips, 0.2)
        self.assertEqual(model.london_pips, 0.5)
        self.assertEqual(model.ny_pips, 0.7)
        self.assertEqual(model.overlap_pips, 1.0)

    def test_create_session_model_custom(self):
        """Test creating session model with custom parameters"""
        config = {
            'model': 'session',
            'asian_pips': 0.3,
            'london_pips': 0.6,
            'ny_pips': 0.8,
            'overlap_pips': 1.2
        }
        model = create_slippage_model(config)
        self.assertIsInstance(model, SessionSlippageModel)
        self.assertEqual(model.asian_pips, 0.3)
        self.assertEqual(model.london_pips, 0.6)
        self.assertEqual(model.ny_pips, 0.8)
        self.assertEqual(model.overlap_pips, 1.2)

    def test_create_model_case_insensitive(self):
        """Test that model type is case-insensitive"""
        config_lower = {'model': 'fixed'}
        config_upper = {'model': 'FIXED'}
        config_mixed = {'model': 'Fixed'}

        model1 = create_slippage_model(config_lower)
        model2 = create_slippage_model(config_upper)
        model3 = create_slippage_model(config_mixed)

        self.assertIsInstance(model1, FixedSlippageModel)
        self.assertIsInstance(model2, FixedSlippageModel)
        self.assertIsInstance(model3, FixedSlippageModel)

    def test_create_model_missing_model_key_raises_error(self):
        """Test that missing 'model' key raises ValueError"""
        config = {'fixed_pips': 0.5}
        with self.assertRaises(ValueError) as context:
            create_slippage_model(config)
        self.assertIn("'model' key", str(context.exception))

    def test_create_model_unknown_type_raises_error(self):
        """Test that unknown model type raises ValueError"""
        config = {'model': 'unknown_model'}
        with self.assertRaises(ValueError) as context:
            create_slippage_model(config)
        self.assertIn("Unknown slippage model type", str(context.exception))
        self.assertIn("unknown_model", str(context.exception))
        self.assertIn("fixed", str(context.exception))
        self.assertIn("volatility", str(context.exception))
        self.assertIn("session", str(context.exception))


if __name__ == '__main__':
    unittest.main()
