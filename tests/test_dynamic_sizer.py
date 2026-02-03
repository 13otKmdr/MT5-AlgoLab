"""
Unit tests for Dynamic Position Sizer
Tests performance-based position sizing calculations, sizing methods, and cache management
"""
import unittest
from StrategyFactory.position_sizing.dynamic_sizer import (
    DynamicPositionSizer,
    PerformanceMetrics,
    SizingRecommendation,
    SizingMethod
)


class TestDynamicPositionSizerInitialization(unittest.TestCase):
    """Test DynamicPositionSizer initialization and basic properties"""

    def test_default_initialization(self):
        """Test initialization with default parameters"""
        sizer = DynamicPositionSizer()

        self.assertEqual(sizer.base_risk, 0.01)
        self.assertEqual(sizer.max_risk, 0.03)
        self.assertEqual(sizer.min_risk, 0.005)
        self.assertEqual(sizer.sizing_method, SizingMethod.LINEAR)
        self.assertEqual(sizer.min_trades, 20)

    def test_custom_initialization(self):
        """Test initialization with custom parameters"""
        sizer = DynamicPositionSizer(
            base_risk_percent=0.02,
            max_risk_percent=0.05,
            min_risk_percent=0.01,
            sizing_method=SizingMethod.EXPONENTIAL,
            min_trades_for_confidence=30
        )

        self.assertEqual(sizer.base_risk, 0.02)
        self.assertEqual(sizer.max_risk, 0.05)
        self.assertEqual(sizer.min_risk, 0.01)
        self.assertEqual(sizer.sizing_method, SizingMethod.EXPONENTIAL)
        self.assertEqual(sizer.min_trades, 30)

    def test_cache_initialization(self):
        """Test that performance cache starts empty"""
        sizer = DynamicPositionSizer()
        self.assertEqual(len(sizer._performance_cache), 0)


class TestPerformanceMetricsInitialization(unittest.TestCase):
    """Test PerformanceMetrics dataclass"""

    def test_standard_metrics(self):
        """Test creating metrics with all standard fields"""
        metrics = PerformanceMetrics(
            win_rate=0.55,
            profit_factor=1.5,
            recent_trades=50,
            avg_win=100.0,
            avg_loss=50.0,
            max_drawdown=0.10
        )

        self.assertEqual(metrics.win_rate, 0.55)
        self.assertEqual(metrics.profit_factor, 1.5)
        self.assertEqual(metrics.recent_trades, 50)
        self.assertEqual(metrics.avg_win, 100.0)
        self.assertEqual(metrics.avg_loss, 50.0)
        self.assertEqual(metrics.max_drawdown, 0.10)

    def test_metrics_with_optional_sharpe(self):
        """Test creating metrics with optional Sharpe ratio"""
        metrics = PerformanceMetrics(
            win_rate=0.60,
            profit_factor=2.0,
            recent_trades=30,
            avg_win=80.0,
            avg_loss=40.0,
            max_drawdown=0.08,
            sharpe_ratio=1.5
        )

        self.assertEqual(metrics.sharpe_ratio, 1.5)

    def test_metrics_without_sharpe(self):
        """Test creating metrics without Sharpe ratio (default None)"""
        metrics = PerformanceMetrics(
            win_rate=0.50,
            profit_factor=1.0,
            recent_trades=10,
            avg_win=50.0,
            avg_loss=50.0,
            max_drawdown=0.15
        )

        self.assertIsNone(metrics.sharpe_ratio)


class TestPerformanceScoreCalculation(unittest.TestCase):
    """Test performance score calculation logic"""

    def setUp(self):
        """Set up test fixture"""
        self.sizer = DynamicPositionSizer()

    def test_excellent_performance(self):
        """Test score for excellent performance (high win rate, high profit factor, low DD)"""
        metrics = PerformanceMetrics(
            win_rate=0.70,
            profit_factor=3.0,
            recent_trades=50,
            avg_win=100.0,
            avg_loss=50.0,
            max_drawdown=0.05
        )

        score = self.sizer.calculate_performance_score(metrics)
        self.assertGreater(score, 0.5)

    def test_good_performance(self):
        """Test score for good performance"""
        metrics = PerformanceMetrics(
            win_rate=0.60,
            profit_factor=2.0,
            recent_trades=50,
            avg_win=80.0,
            avg_loss=50.0,
            max_drawdown=0.10
        )

        score = self.sizer.calculate_performance_score(metrics)
        # Score = (0.6-0.5)*2*0.4 + min((2.0-1.0)/2.0, 1.0)*0.4 - min(0.10/0.20, 1.0)*0.2
        # Score = 0.08 + 0.2 - 0.1 = 0.18
        self.assertGreater(score, 0.1)
        self.assertLess(score, 0.3)

    def test_breakeven_performance(self):
        """Test score for breakeven performance"""
        metrics = PerformanceMetrics(
            win_rate=0.50,
            profit_factor=1.0,
            recent_trades=50,
            avg_win=50.0,
            avg_loss=50.0,
            max_drawdown=0.05
        )

        score = self.sizer.calculate_performance_score(metrics)
        # Should be near zero, but negative due to drawdown penalty
        self.assertLess(score, 0.1)

    def test_poor_performance(self):
        """Test score for poor performance (low win rate, low profit factor, high DD)"""
        metrics = PerformanceMetrics(
            win_rate=0.35,
            profit_factor=0.8,
            recent_trades=50,
            avg_win=50.0,
            avg_loss=80.0,
            max_drawdown=0.25
        )

        score = self.sizer.calculate_performance_score(metrics)
        self.assertLess(score, -0.3)

    def test_negative_profit_factor(self):
        """Test score with negative profit factor (losing strategy)"""
        metrics = PerformanceMetrics(
            win_rate=0.30,
            profit_factor=-0.5,
            recent_trades=50,
            avg_win=30.0,
            avg_loss=100.0,
            max_drawdown=0.30
        )

        score = self.sizer.calculate_performance_score(metrics)
        self.assertLess(score, -0.5)

    def test_trade_count_confidence_adjustment(self):
        """Test that low trade count reduces confidence in score"""
        # Same metrics but different trade counts
        metrics_high_conf = PerformanceMetrics(
            win_rate=0.70,
            profit_factor=2.5,
            recent_trades=100,
            avg_win=100.0,
            avg_loss=50.0,
            max_drawdown=0.08
        )

        metrics_low_conf = PerformanceMetrics(
            win_rate=0.70,
            profit_factor=2.5,
            recent_trades=5,  # Only 5 trades
            avg_win=100.0,
            avg_loss=50.0,
            max_drawdown=0.08
        )

        score_high = self.sizer.calculate_performance_score(metrics_high_conf)
        score_low = self.sizer.calculate_performance_score(metrics_low_conf)

        # Low confidence should have lower score
        self.assertGreater(score_high, score_low)

    def test_score_floor(self):
        """Test that score is floored at -1.0"""
        metrics = PerformanceMetrics(
            win_rate=0.0,
            profit_factor=0.0,
            recent_trades=50,
            avg_win=1.0,
            avg_loss=1000.0,
            max_drawdown=1.0  # 100% drawdown
        )

        score = self.sizer.calculate_performance_score(metrics)
        self.assertGreaterEqual(score, -1.0)


class TestSizeAdjustmentCalculation(unittest.TestCase):
    """Test size adjustment calculation for different sizing methods"""

    def setUp(self):
        """Set up test fixture"""
        self.sizer = DynamicPositionSizer()

    def test_fixed_method(self):
        """Test FIXED method always returns 1.0"""
        multiplier = self.sizer.calculate_size_adjustment(
            performance_score=0.5,
            sizing_method=SizingMethod.FIXED
        )
        self.assertEqual(multiplier, 1.0)

    def test_linear_method_positive_score(self):
        """Test LINEAR method with positive score"""
        multiplier = self.sizer.calculate_size_adjustment(
            performance_score=0.5,
            sizing_method=SizingMethod.LINEAR
        )
        # Should be 1.0 + 0.5 = 1.5
        self.assertAlmostEqual(multiplier, 1.5, places=1)

    def test_linear_method_negative_score(self):
        """Test LINEAR method with negative score"""
        multiplier = self.sizer.calculate_size_adjustment(
            performance_score=-0.5,
            sizing_method=SizingMethod.LINEAR
        )
        # Should be 1.0 + (-0.5) = 0.5
        self.assertAlmostEqual(multiplier, 0.5, places=1)

    def test_linear_method_zero_score(self):
        """Test LINEAR method with zero score"""
        multiplier = self.sizer.calculate_size_adjustment(
            performance_score=0.0,
            sizing_method=SizingMethod.LINEAR
        )
        self.assertEqual(multiplier, 1.0)

    def test_linear_method_upper_bound(self):
        """Test LINEAR method upper bound (max 3.0)"""
        multiplier = self.sizer.calculate_size_adjustment(
            performance_score=5.0,  # Very high score
            sizing_method=SizingMethod.LINEAR
        )
        self.assertLessEqual(multiplier, 3.0)

    def test_linear_method_lower_bound(self):
        """Test LINEAR method lower bound (min 0.1)"""
        multiplier = self.sizer.calculate_size_adjustment(
            performance_score=-5.0,  # Very low score
            sizing_method=SizingMethod.LINEAR
        )
        self.assertGreaterEqual(multiplier, 0.1)

    def test_exponential_method_positive_score(self):
        """Test EXPONENTIAL method with positive score"""
        multiplier = self.sizer.calculate_size_adjustment(
            performance_score=0.5,
            sizing_method=SizingMethod.EXPONENTIAL
        )
        # Should be 1.0 + (0.5 ^ 1.5) ≈ 1.0 + 0.35 = 1.35
        self.assertGreater(multiplier, 1.0)

    def test_exponential_method_negative_score(self):
        """Test EXPONENTIAL method with negative score (uses linear)"""
        multiplier = self.sizer.calculate_size_adjustment(
            performance_score=-0.3,
            sizing_method=SizingMethod.EXPONENTIAL
        )
        # Should use linear for negative: 1.0 + (-0.3) = 0.7
        self.assertAlmostEqual(multiplier, 0.7, places=1)

    def test_exponential_method_bounds(self):
        """Test EXPONENTIAL method bounds (min 0.1, max 4.0)"""
        # Test upper bound
        multiplier_high = self.sizer.calculate_size_adjustment(
            performance_score=2.0,
            sizing_method=SizingMethod.EXPONENTIAL
        )
        self.assertLessEqual(multiplier_high, 4.0)

        # Test lower bound
        multiplier_low = self.sizer.calculate_size_adjustment(
            performance_score=-5.0,
            sizing_method=SizingMethod.EXPONENTIAL
        )
        self.assertGreaterEqual(multiplier_low, 0.1)

    def test_kelly_method_positive_edge(self):
        """Test KELLY method with positive edge (score > 0.2)"""
        multiplier = self.sizer.calculate_size_adjustment(
            performance_score=0.5,
            sizing_method=SizingMethod.KELLY
        )
        # Should be 1.0 + (0.5 * 1.5) = 1.75
        self.assertAlmostEqual(multiplier, 1.75, places=1)

    def test_kelly_method_weak_edge(self):
        """Test KELLY method with weak edge (score <= 0.2)"""
        multiplier = self.sizer.calculate_size_adjustment(
            performance_score=0.1,
            sizing_method=SizingMethod.KELLY
        )
        # Should use conservative 0.5
        self.assertEqual(multiplier, 0.5)

    def test_kelly_method_negative(self):
        """Test KELLY method with negative score"""
        multiplier = self.sizer.calculate_size_adjustment(
            performance_score=-0.3,
            sizing_method=SizingMethod.KELLY
        )
        # Should use conservative 0.5
        self.assertEqual(multiplier, 0.5)

    def test_kelly_method_bounds(self):
        """Test KELLY method bounds (min 0.1, max 2.5)"""
        # Test upper bound
        multiplier_high = self.sizer.calculate_size_adjustment(
            performance_score=1.5,
            sizing_method=SizingMethod.KELLY
        )
        self.assertLessEqual(multiplier_high, 2.5)

        # Test lower bound
        multiplier_low = self.sizer.calculate_size_adjustment(
            performance_score=-2.0,
            sizing_method=SizingMethod.KELLY
        )
        self.assertGreaterEqual(multiplier_low, 0.1)

    def test_default_sizing_method(self):
        """Test that default sizing method is used when none specified"""
        sizer = DynamicPositionSizer(sizing_method=SizingMethod.EXPONENTIAL)
        multiplier = sizer.calculate_size_adjustment(performance_score=0.5)
        # Should use EXPONENTIAL (instance default)
        self.assertGreater(multiplier, 1.0)
        self.assertNotAlmostEqual(multiplier, 1.5, places=1)


class TestPositionSizeCalculation(unittest.TestCase):
    """Test get_position_size method"""

    def setUp(self):
        """Set up test fixture"""
        self.sizer = DynamicPositionSizer(
            base_risk_percent=0.01,
            max_risk_percent=0.03,
            min_risk_percent=0.005
        )

    def test_insufficient_trades_uses_base_risk(self):
        """Test that insufficient trades returns base risk"""
        metrics = PerformanceMetrics(
            win_rate=0.80,
            profit_factor=3.0,
            recent_trades=5,  # Less than min_trades (20)
            avg_win=100.0,
            avg_loss=50.0,
            max_drawdown=0.05
        )

        recommendation = self.sizer.get_position_size(
            symbol="EURUSD",
            strategy_id="strategy_1",
            metrics=metrics
        )

        self.assertEqual(recommendation.base_risk_percent, 0.01)
        self.assertEqual(recommendation.adjusted_risk_percent, 0.01)
        self.assertEqual(recommendation.performance_score, 0.0)
        self.assertEqual(recommendation.sizing_method, SizingMethod.FIXED)
        self.assertIn("insufficient", recommendation.rationale.lower())

    def test_none_metrics_uses_base_risk(self):
        """Test that None metrics returns base risk"""
        recommendation = self.sizer.get_position_size(
            symbol="GBPUSD",
            strategy_id="strategy_2",
            metrics=None
        )

        self.assertEqual(recommendation.adjusted_risk_percent, 0.01)
        self.assertEqual(recommendation.performance_score, 0.0)

    def test_good_performance_increases_size(self):
        """Test that good performance increases position size"""
        metrics = PerformanceMetrics(
            win_rate=0.65,
            profit_factor=2.2,
            recent_trades=50,
            avg_win=100.0,
            avg_loss=50.0,
            max_drawdown=0.08
        )

        recommendation = self.sizer.get_position_size(
            symbol="USDJPY",
            strategy_id="strategy_3",
            metrics=metrics
        )

        # Should be greater than base risk
        self.assertGreater(recommendation.adjusted_risk_percent, 0.01)
        self.assertGreater(recommendation.performance_score, 0.0)

    def test_poor_performance_decreases_size(self):
        """Test that poor performance decreases position size"""
        metrics = PerformanceMetrics(
            win_rate=0.35,
            profit_factor=0.7,
            recent_trades=50,
            avg_win=40.0,
            avg_loss=80.0,
            max_drawdown=0.20
        )

        recommendation = self.sizer.get_position_size(
            symbol="XAUUSD",
            strategy_id="strategy_4",
            metrics=metrics
        )

        # Should be less than base risk
        self.assertLess(recommendation.adjusted_risk_percent, 0.01)
        self.assertLess(recommendation.performance_score, 0.0)

    def test_max_risk_bound(self):
        """Test that max risk bound is enforced"""
        metrics = PerformanceMetrics(
            win_rate=0.90,
            profit_factor=5.0,
            recent_trades=100,
            avg_win=200.0,
            avg_loss=20.0,
            max_drawdown=0.02
        )

        recommendation = self.sizer.get_position_size(
            symbol="BTCUSD",
            strategy_id="strategy_5",
            metrics=metrics
        )

        # Should not exceed max_risk
        self.assertLessEqual(recommendation.adjusted_risk_percent, 0.03)

    def test_min_risk_bound(self):
        """Test that min risk bound is enforced"""
        metrics = PerformanceMetrics(
            win_rate=0.20,
            profit_factor=0.3,
            recent_trades=50,
            avg_win=20.0,
            avg_loss=150.0,
            max_drawdown=0.40
        )

        recommendation = self.sizer.get_position_size(
            symbol="US500",
            strategy_id="strategy_6",
            metrics=metrics
        )

        # Should not go below min_risk
        self.assertGreaterEqual(recommendation.adjusted_risk_percent, 0.005)

    def test_sizing_recommendation_structure(self):
        """Test that recommendation has correct structure"""
        metrics = PerformanceMetrics(
            win_rate=0.55,
            profit_factor=1.5,
            recent_trades=30,
            avg_win=80.0,
            avg_loss=60.0,
            max_drawdown=0.10
        )

        recommendation = self.sizer.get_position_size(
            symbol="EURUSD",
            strategy_id="strategy_7",
            metrics=metrics
        )

        # Check all fields
        self.assertEqual(recommendation.symbol, "EURUSD")
        self.assertEqual(recommendation.strategy_id, "strategy_7")
        self.assertIsInstance(recommendation.base_risk_percent, float)
        self.assertIsInstance(recommendation.adjusted_risk_percent, float)
        self.assertIsInstance(recommendation.performance_score, float)
        self.assertIsInstance(recommendation.rationale, str)
        self.assertIsInstance(recommendation.sizing_method, SizingMethod)


class TestRationaleGeneration(unittest.TestCase):
    """Test rationale generation"""

    def setUp(self):
        """Set up test fixture"""
        self.sizer = DynamicPositionSizer()

    def test_excellent_performance_rationale(self):
        """Test rationale for excellent performance"""
        metrics = PerformanceMetrics(
            win_rate=0.75,
            profit_factor=3.0,
            recent_trades=50,
            avg_win=100.0,
            avg_loss=40.0,
            max_drawdown=0.05
        )

        score = self.sizer.calculate_performance_score(metrics)
        multiplier = 1.5
        rationale = self.sizer._generate_rationale(score, multiplier, metrics)

        # Score = 0.2 + 0.4 - 0.05 = 0.55, which is "Good" range (0.4-0.8)
        self.assertIn("Good", rationale)
        self.assertIn("75.0%", rationale)  # Win rate
        self.assertIn("3.00", rationale)  # Profit factor
        self.assertIn("↑", rationale)  # Increased size

    def test_poor_performance_rationale(self):
        """Test rationale for poor performance"""
        metrics = PerformanceMetrics(
            win_rate=0.35,
            profit_factor=0.7,
            recent_trades=50,
            avg_win=40.0,
            avg_loss=80.0,
            max_drawdown=0.20
        )

        score = self.sizer.calculate_performance_score(metrics)
        multiplier = 0.6
        rationale = self.sizer._generate_rationale(score, multiplier, metrics)

        self.assertIn("Poor", rationale)
        self.assertIn("↓", rationale)  # Decreased size

    def test_high_drawdown_mentioned(self):
        """Test that high drawdown is mentioned in rationale"""
        metrics = PerformanceMetrics(
            win_rate=0.55,
            profit_factor=1.5,
            recent_trades=50,
            avg_win=80.0,
            avg_loss=60.0,
            max_drawdown=0.15  # > 10%
        )

        score = self.sizer.calculate_performance_score(metrics)
        multiplier = 1.0
        rationale = self.sizer._generate_rationale(score, multiplier, metrics)

        self.assertIn("High drawdown", rationale)

    def test_base_size_maintained_rationale(self):
        """Test rationale when base size is maintained"""
        metrics = PerformanceMetrics(
            win_rate=0.50,
            profit_factor=1.0,
            recent_trades=50,
            avg_win=60.0,
            avg_loss=60.0,
            max_drawdown=0.08
        )

        score = self.sizer.calculate_performance_score(metrics)
        multiplier = 1.0  # No change
        rationale = self.sizer._generate_rationale(score, multiplier, metrics)

        self.assertIn("→", rationale)  # Base size maintained


class TestCacheManagement(unittest.TestCase):
    """Test performance metrics cache management"""

    def setUp(self):
        """Set up test fixture"""
        self.sizer = DynamicPositionSizer()

    def test_update_metrics(self):
        """Test updating metrics in cache"""
        metrics = PerformanceMetrics(
            win_rate=0.60,
            profit_factor=2.0,
            recent_trades=40,
            avg_win=100.0,
            avg_loss=50.0,
            max_drawdown=0.10
        )

        self.sizer.update_metrics("strategy_1", metrics)

        # Should be in cache
        cached = self.sizer.get_metrics("strategy_1")
        self.assertIsNotNone(cached)
        self.assertEqual(cached.win_rate, 0.60)
        self.assertEqual(cached.profit_factor, 2.0)

    def test_get_metrics_returns_none_for_missing(self):
        """Test that get_metrics returns None for missing strategy"""
        cached = self.sizer.get_metrics("nonexistent")
        self.assertIsNone(cached)

    def test_get_position_size_uses_cached_metrics(self):
        """Test that get_position_size uses cached metrics when not provided"""
        metrics = PerformanceMetrics(
            win_rate=0.65,
            profit_factor=2.2,
            recent_trades=50,
            avg_win=100.0,
            avg_loss=50.0,
            max_drawdown=0.08
        )

        # Cache the metrics
        self.sizer.update_metrics("strategy_1", metrics)

        # Get recommendation without providing metrics
        recommendation = self.sizer.get_position_size(
            symbol="EURUSD",
            strategy_id="strategy_1",
            metrics=None  # Should use cached
        )

        # Should use cached metrics (not base risk)
        self.assertNotEqual(recommendation.adjusted_risk_percent, self.sizer.base_risk)

    def test_reset_cache(self):
        """Test resetting cache"""
        metrics = PerformanceMetrics(
            win_rate=0.60,
            profit_factor=2.0,
            recent_trades=40,
            avg_win=100.0,
            avg_loss=50.0,
            max_drawdown=0.10
        )

        self.sizer.update_metrics("strategy_1", metrics)
        self.sizer.update_metrics("strategy_2", metrics)

        # Verify cache has entries
        self.assertIsNotNone(self.sizer.get_metrics("strategy_1"))
        self.assertIsNotNone(self.sizer.get_metrics("strategy_2"))

        # Reset cache
        self.sizer.reset_cache()

        # Cache should be empty
        self.assertIsNone(self.sizer.get_metrics("strategy_1"))
        self.assertIsNone(self.sizer.get_metrics("strategy_2"))


class TestPortfolioSizeCalculation(unittest.TestCase):
    """Test calculate_portfolio_sizes method"""

    def setUp(self):
        """Set up test fixture"""
        self.sizer = DynamicPositionSizer()

    def test_portfolio_size_calculation(self):
        """Test calculating sizes for multiple strategies"""
        strategy_configs = [
            {
                'symbol': 'EURUSD',
                'strategy_id': 'strategy_1',
                'metrics': PerformanceMetrics(
                    win_rate=0.65,
                    profit_factor=2.0,
                    recent_trades=50,
                    avg_win=100.0,
                    avg_loss=50.0,
                    max_drawdown=0.08
                )
            },
            {
                'symbol': 'GBPUSD',
                'strategy_id': 'strategy_2',
                'metrics': PerformanceMetrics(
                    win_rate=0.55,
                    profit_factor=1.5,
                    recent_trades=40,
                    avg_win=80.0,
                    avg_loss=60.0,
                    max_drawdown=0.10
                )
            },
            {
                'symbol': 'USDJPY',
                'strategy_id': 'strategy_3',
                'metrics': None  # No metrics
            }
        ]

        recommendations = self.sizer.calculate_portfolio_sizes(strategy_configs)

        # Should have recommendations for all strategies
        self.assertEqual(len(recommendations), 3)

        # Check structure
        self.assertIn('strategy_1', recommendations)
        self.assertIn('strategy_2', recommendations)
        self.assertIn('strategy_3', recommendations)

        # Strategy 3 should have base risk (no metrics)
        self.assertEqual(recommendations['strategy_3'].adjusted_risk_percent, self.sizer.base_risk)

    def test_empty_portfolio(self):
        """Test calculating sizes for empty portfolio"""
        recommendations = self.sizer.calculate_portfolio_sizes([])
        self.assertEqual(len(recommendations), 0)

    def test_portfolio_with_mixed_trade_counts(self):
        """Test portfolio with mixed trade counts (some above/below threshold)"""
        strategy_configs = [
            {
                'symbol': 'EURUSD',
                'strategy_id': 'strategy_1',
                'metrics': PerformanceMetrics(
                    win_rate=0.70,
                    profit_factor=2.5,
                    recent_trades=100,  # Above threshold
                    avg_win=100.0,
                    avg_loss=50.0,
                    max_drawdown=0.05
                )
            },
            {
                'symbol': 'GBPUSD',
                'strategy_id': 'strategy_2',
                'metrics': PerformanceMetrics(
                    win_rate=0.70,
                    profit_factor=2.5,
                    recent_trades=10,  # Below threshold
                    avg_win=100.0,
                    avg_loss=50.0,
                    max_drawdown=0.05
                )
            }
        ]

        recommendations = self.sizer.calculate_portfolio_sizes(strategy_configs)

        # Strategy 1 should have increased size
        self.assertGreater(
            recommendations['strategy_1'].adjusted_risk_percent,
            self.sizer.base_risk
        )

        # Strategy 2 should have base risk (insufficient trades)
        self.assertEqual(
            recommendations['strategy_2'].adjusted_risk_percent,
            self.sizer.base_risk
        )


class TestEdgeCases(unittest.TestCase):
    """Test edge cases and boundary conditions"""

    def setUp(self):
        """Set up test fixture"""
        self.sizer = DynamicPositionSizer()

    def test_zero_win_rate(self):
        """Test with zero win rate"""
        metrics = PerformanceMetrics(
            win_rate=0.0,
            profit_factor=0.5,
            recent_trades=50,
            avg_win=0.0,
            avg_loss=100.0,
            max_drawdown=0.30
        )

        score = self.sizer.calculate_performance_score(metrics)
        self.assertLess(score, -0.5)

    def test_perfect_win_rate(self):
        """Test with 100% win rate"""
        metrics = PerformanceMetrics(
            win_rate=1.0,
            profit_factor=5.0,
            recent_trades=50,
            avg_win=100.0,
            avg_loss=0.0,
            max_drawdown=0.0
        )

        score = self.sizer.calculate_performance_score(metrics)
        self.assertGreater(score, 0.5)

    def test_zero_profit_factor(self):
        """Test with zero profit factor"""
        metrics = PerformanceMetrics(
            win_rate=0.50,
            profit_factor=0.0,
            recent_trades=50,
            avg_win=0.0,
            avg_loss=100.0,
            max_drawdown=0.20
        )

        score = self.sizer.calculate_performance_score(metrics)
        self.assertLess(score, 0.0)

    def test_very_high_profit_factor(self):
        """Test with very high profit factor"""
        metrics = PerformanceMetrics(
            win_rate=0.60,
            profit_factor=10.0,
            recent_trades=50,
            avg_win=200.0,
            avg_loss=20.0,
            max_drawdown=0.05
        )

        score = self.sizer.calculate_performance_score(metrics)
        # Profit score should be capped at 1.0
        self.assertGreater(score, 0.3)

    def test_zero_drawdown(self):
        """Test with zero drawdown"""
        metrics = PerformanceMetrics(
            win_rate=0.60,
            profit_factor=2.0,
            recent_trades=50,
            avg_win=100.0,
            avg_loss=50.0,
            max_drawdown=0.0
        )

        score = self.sizer.calculate_performance_score(metrics)
        # No drawdown penalty
        self.assertGreater(score, 0.2)

    def test_maximum_drawdown(self):
        """Test with maximum drawdown"""
        metrics = PerformanceMetrics(
            win_rate=0.60,
            profit_factor=2.0,
            recent_trades=50,
            avg_win=100.0,
            avg_loss=50.0,
            max_drawdown=1.0  # 100% drawdown
        )

        score = self.sizer.calculate_performance_score(metrics)
        # Score = 0.08 + 0.2 - 0.2 = 0.08 (positive because good metrics offset drawdown penalty)
        # Should have penalty but may still be positive with good metrics
        self.assertLess(score, 0.2)

    def test_extreme_base_risk_values(self):
        """Test with extreme base risk values"""
        sizer = DynamicPositionSizer(
            base_risk_percent=0.10,  # 10% base risk
            max_risk_percent=0.20,  # 20% max risk
            min_risk_percent=0.01  # 1% min risk
        )

        metrics = PerformanceMetrics(
            win_rate=0.70,
            profit_factor=3.0,
            recent_trades=50,
            avg_win=100.0,
            avg_loss=50.0,
            max_drawdown=0.05
        )

        recommendation = sizer.get_position_size(
            symbol="EURUSD",
            strategy_id="strategy_1",
            metrics=metrics
        )

        # Should scale with high base risk
        self.assertGreater(recommendation.adjusted_risk_percent, 0.10)

    def test_all_sizing_methods_with_same_metrics(self):
        """Test all sizing methods with the same metrics"""
        metrics = PerformanceMetrics(
            win_rate=0.60,
            profit_factor=2.0,
            recent_trades=50,
            avg_win=100.0,
            avg_loss=50.0,
            max_drawdown=0.10
        )

        methods = [
            SizingMethod.FIXED,
            SizingMethod.LINEAR,
            SizingMethod.EXPONENTIAL,
            SizingMethod.KELLY
        ]

        recommendations = {}
        for method in methods:
            recommendations[method] = self.sizer.get_position_size(
                symbol="EURUSD",
                strategy_id="strategy_1",
                metrics=metrics,
                sizing_method=method
            )

        # FIXED should have base risk
        self.assertEqual(
            recommendations[SizingMethod.FIXED].adjusted_risk_percent,
            self.sizer.base_risk
        )

        # Others should vary
        risks = [r.adjusted_risk_percent for r in recommendations.values()]
        self.assertEqual(len(set(risks)), len(risks))  # All should be different


if __name__ == "__main__":
    unittest.main()
