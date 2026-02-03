"""
Unit tests for RebalancingEngine

Tests the portfolio rebalancing logic including:
- Performance score calculation
- Correlation adjustments
- Weight optimization
- Risk metrics calculation
- Rebalancing recommendations
"""
import unittest
from StrategyFactory.risk.rebalancing_engine import (
    RebalancingEngine,
    RebalanceTrigger,
    StrategyAllocation,
    RebalanceRecommendation
)


class TestRebalancingEngineInit(unittest.TestCase):
    """Test RebalancingEngine initialization"""

    def test_default_initialization(self):
        """Test engine with default parameters"""
        engine = RebalancingEngine()

        self.assertEqual(engine.min_weight_change, 0.05)
        self.assertEqual(engine.max_single_weight, 0.30)
        self.assertEqual(engine.correlation_weight, 0.2)
        self.assertEqual(engine.performance_weight, 0.8)
        self.assertEqual(engine.min_trades, 20)

    def test_custom_initialization(self):
        """Test engine with custom parameters"""
        engine = RebalancingEngine(
            min_weight_change=0.10,
            max_single_strategy_weight=0.40,
            correlation_penalty_weight=0.3,
            performance_weight=0.7,
            min_trades_for_rebalance=50
        )

        self.assertEqual(engine.min_weight_change, 0.10)
        self.assertEqual(engine.max_single_weight, 0.40)
        self.assertEqual(engine.correlation_weight, 0.3)
        self.assertEqual(engine.performance_weight, 0.7)
        self.assertEqual(engine.min_trades, 50)

    def test_weight_normalization_warning(self):
        """Test that non-summing weights trigger normalization"""
        # This should log a warning but not raise an error
        engine = RebalancingEngine(
            correlation_penalty_weight=0.5,
            performance_weight=0.8  # Sum = 1.3, not 1.0
        )

        # Weights should be normalized to sum to 1.0
        # 0.5 / 1.3 = 0.3846..., 0.8 / 1.3 = 0.6153...
        self.assertAlmostEqual(engine.correlation_weight + engine.performance_weight, 1.0, places=5)
        self.assertAlmostEqual(engine.correlation_weight, 0.5 / 1.3, places=5)
        self.assertAlmostEqual(engine.performance_weight, 0.8 / 1.3, places=5)


class TestCalculatePerformanceScores(unittest.TestCase):
    """Test performance score calculation"""

    def setUp(self):
        self.engine = RebalancingEngine()

    def test_excellent_performance(self):
        """Test score for excellent performance"""
        strategies = [{
            'strategy_id': 'strat_1',
            'symbol': 'EURUSD',
            'metrics': {
                'win_rate': 0.70,
                'profit_factor': 2.5,
                'sharpe_ratio': 2.0,
                'max_drawdown': -0.05,
                'total_trades': 100
            }
        }]

        scores = self.engine._calculate_performance_scores(strategies)

        self.assertIn('strat_1', scores)
        self.assertGreater(scores['strat_1'], 0.5)  # Should be high
        self.assertLessEqual(scores['strat_1'], 1.0)

    def test_good_performance(self):
        """Test score for good performance"""
        strategies = [{
            'strategy_id': 'strat_1',
            'symbol': 'EURUSD',
            'metrics': {
                'win_rate': 0.60,
                'profit_factor': 1.8,
                'sharpe_ratio': 1.5,
                'max_drawdown': -0.10,
                'total_trades': 80
            }
        }]

        scores = self.engine._calculate_performance_scores(strategies)

        self.assertIn('strat_1', scores)
        self.assertGreater(scores['strat_1'], 0.2)
        self.assertLess(scores['strat_1'], 0.6)

    def test_breakeven_performance(self):
        """Test score for breakeven strategy"""
        strategies = [{
            'strategy_id': 'strat_1',
            'symbol': 'EURUSD',
            'metrics': {
                'win_rate': 0.50,
                'profit_factor': 1.0,
                'sharpe_ratio': 0.0,
                'max_drawdown': 0.0,
                'total_trades': 50
            }
        }]

        scores = self.engine._calculate_performance_scores(strategies)

        self.assertIn('strat_1', scores)
        # Breakeven should have score around 0
        self.assertAlmostEqual(scores['strat_1'], 0.0, delta=0.1)

    def test_poor_performance(self):
        """Test score for poor performance"""
        strategies = [{
            'strategy_id': 'strat_1',
            'symbol': 'EURUSD',
            'metrics': {
                'win_rate': 0.30,
                'profit_factor': 0.5,
                'sharpe_ratio': -2.0,
                'max_drawdown': 0.40,  # Use positive value (40% drawdown)
                'total_trades': 60
            }
        }]

        scores = self.engine._calculate_performance_scores(strategies)

        self.assertIn('strat_1', scores)
        self.assertLess(scores['strat_1'], 0.0)

    def test_insufficient_trades_penalty(self):
        """Test that low trade counts reduce score due to confidence"""
        strategies = [{
            'strategy_id': 'strat_1',
            'symbol': 'EURUSD',
            'metrics': {
                'win_rate': 0.70,
                'profit_factor': 2.5,
                'sharpe_ratio': 2.0,
                'max_drawdown': -0.05,
                'total_trades': 5  # Very low
            }
        }]

        scores = self.engine._calculate_performance_scores(strategies)

        # Score should be reduced due to low confidence
        self.assertLess(scores['strat_1'], 0.3)

    def test_zero_trades(self):
        """Test handling of zero trades"""
        strategies = [{
            'strategy_id': 'strat_1',
            'symbol': 'EURUSD',
            'metrics': {
                'win_rate': 0.70,
                'profit_factor': 2.5,
                'total_trades': 0
            }
        }]

        scores = self.engine._calculate_performance_scores(strategies)

        self.assertEqual(scores['strat_1'], 0.0)

    def test_missing_metrics_defaults(self):
        """Test that missing metrics use default values"""
        strategies = [{
            'strategy_id': 'strat_1',
            'symbol': 'EURUSD',
            'metrics': {
                'win_rate': 0.60
                # Missing other metrics
            }
        }]

        # Should not raise error
        scores = self.engine._calculate_performance_scores(strategies)
        self.assertIn('strat_1', scores)

    def test_floor_at_negative_one(self):
        """Test that scores are floored at -1.0"""
        strategies = [{
            'strategy_id': 'strat_1',
            'symbol': 'EURUSD',
            'metrics': {
                'win_rate': 0.30,
                'profit_factor': 0.5,
                'sharpe_ratio': -2.0,
                'max_drawdown': -0.50,
                'total_trades': 100
            }
        }]

        scores = self.engine._calculate_performance_scores(strategies)

        self.assertGreaterEqual(scores['strat_1'], -1.0)


class TestCalculateCorrelationAdjustments(unittest.TestCase):
    """Test correlation-based weight adjustments"""

    def setUp(self):
        self.engine = RebalancingEngine()

    def test_no_correlation_matrix(self):
        """Test with no correlation matrix provided"""
        strategies = [{
            'strategy_id': 'strat_1',
            'symbol': 'EURUSD',
            'metrics': {'total_trades': 50}
        }]

        adjustments = self.engine._calculate_correlation_adjustments(
            strategies,
            {},
            {'strat_1': 0.5}
        )

        self.assertEqual(adjustments['strat_1'], 0.0)

    def test_no_correlated_strategies(self):
        """Test with strategies that have no correlations"""
        strategies = [{
            'strategy_id': 'strat_1',
            'symbol': 'EURUSD',
            'metrics': {'total_trades': 50}
        }]

        correlation_matrix = {}  # Empty matrix
        performance_scores = {'strat_1': 0.5}

        adjustments = self.engine._calculate_correlation_adjustments(
            strategies,
            correlation_matrix,
            performance_scores
        )

        self.assertEqual(adjustments['strat_1'], 0.0)

    def test_high_correlation_with_high_performer(self):
        """Test penalty for high correlation with high-performing strategy"""
        strategies = [
            {
                'strategy_id': 'strat_1',
                'symbol': 'EURUSD',
                'metrics': {'total_trades': 50}
            },
            {
                'strategy_id': 'strat_2',
                'symbol': 'GBPUSD',
                'metrics': {'total_trades': 50}
            }
        ]

        # High correlation between strat_1 and strat_2
        correlation_matrix = {
            ('strat_1', 'strat_2'): 0.85,
            ('strat_2', 'strat_1'): 0.85
        }

        # strat_2 is high-performing
        performance_scores = {
            'strat_1': 0.3,  # Medium performer
            'strat_2': 0.8   # High performer
        }

        adjustments = self.engine._calculate_correlation_adjustments(
            strategies,
            correlation_matrix,
            performance_scores
        )

        # strat_1 should have negative adjustment due to correlation with strat_2
        self.assertLess(adjustments['strat_1'], 0.0)

    def test_low_correlation_no_penalty(self):
        """Test that low correlation doesn't trigger penalty"""
        strategies = [
            {
                'strategy_id': 'strat_1',
                'symbol': 'EURUSD',
                'metrics': {'total_trades': 50}
            }
        ]

        # Low correlation
        correlation_matrix = {
            ('strat_1', 'strat_2'): 0.3
        }

        performance_scores = {
            'strat_1': 0.3,
            'strat_2': 0.8
        }

        adjustments = self.engine._calculate_correlation_adjustments(
            strategies,
            correlation_matrix,
            performance_scores
        )

        # Should have zero adjustment (correlation below threshold)
        self.assertEqual(adjustments['strat_1'], 0.0)

    def test_correlation_with_low_performer_no_penalty(self):
        """Test that correlation with low-performing strategies doesn't penalize"""
        strategies = [
            {
                'strategy_id': 'strat_1',
                'symbol': 'EURUSD',
                'metrics': {'total_trades': 50}
            }
        ]

        # High correlation but with low performer
        correlation_matrix = {
            ('strat_1', 'strat_2'): 0.85
        }

        performance_scores = {
            'strat_1': 0.3,
            'strat_2': 0.2  # Low performer
        }

        adjustments = self.engine._calculate_correlation_adjustments(
            strategies,
            correlation_matrix,
            performance_scores
        )

        # Should have zero adjustment (strat_2 is not high-performing)
        self.assertEqual(adjustments['strat_1'], 0.0)


class TestOptimizeWeights(unittest.TestCase):
    """Test weight optimization algorithm"""

    def setUp(self):
        self.engine = RebalancingEngine()

    def test_basic_weight_optimization(self):
        """Test basic weight calculation from performance scores"""
        strategies = [
            {'strategy_id': 'strat_1', 'symbol': 'EURUSD'},
            {'strategy_id': 'strat_2', 'symbol': 'GBPUSD'},
            {'strategy_id': 'strat_3', 'symbol': 'USDJPY'},
            {'strategy_id': 'strat_4', 'symbol': 'AUDUSD'}
        ]

        performance_scores = {
            'strat_1': 0.9,
            'strat_2': 0.5,
            'strat_3': 0.1,
            'strat_4': -0.5
        }

        correlation_adjustments = {
            'strat_1': 0.0,
            'strat_2': 0.0,
            'strat_3': 0.0,
            'strat_4': 0.0
        }

        weights = self.engine._optimize_weights(
            strategies,
            performance_scores,
            correlation_adjustments,
            None
        )

        # Weights should sum to 1.0
        self.assertAlmostEqual(sum(weights.values()), 1.0, places=5)

        # strat_1 should have highest weight (best performance)
        self.assertGreater(weights['strat_1'], weights['strat_2'])

    def test_max_weight_constraint(self):
        """Test that single strategy weight is capped"""
        strategies = [
            {'strategy_id': 'strat_1', 'symbol': 'EURUSD'},
            {'strategy_id': 'strat_2', 'symbol': 'GBPUSD'},
            {'strategy_id': 'strat_3', 'symbol': 'USDJPY'},
            {'strategy_id': 'strat_4', 'symbol': 'AUDUSD'}
        ]

        # strat_1 vastly outperforms others
        performance_scores = {
            'strat_1': 0.9,
            'strat_2': 0.0,
            'strat_3': 0.0,
            'strat_4': 0.0
        }

        correlation_adjustments = {
            'strat_1': 0.0,
            'strat_2': 0.0,
            'strat_3': 0.0,
            'strat_4': 0.0
        }

        weights = self.engine._optimize_weights(
            strategies,
            performance_scores,
            correlation_adjustments,
            None
        )

        # strat_1 should be near max_single_weight (0.30)
        # Note: May slightly exceed due to re-normalization
        self.assertLess(weights['strat_1'], 0.35)  # Should be close to cap
        # And it should be higher than others which all have equal scores
        self.assertGreater(weights['strat_1'], weights['strat_2'])

    def test_min_weight_constraint(self):
        """Test minimum weight constraint"""
        strategies = [
            {'strategy_id': 'strat_1', 'symbol': 'EURUSD'},
            {'strategy_id': 'strat_2', 'symbol': 'GBPUSD'},
            {'strategy_id': 'strat_3', 'symbol': 'USDJPY'}
        ]

        # All strategies have poor performance
        performance_scores = {
            'strat_1': -0.5,
            'strat_2': -0.6,
            'strat_3': -0.7
        }

        correlation_adjustments = {
            'strat_1': 0.0,
            'strat_2': 0.0,
            'strat_3': 0.0
        }

        weights = self.engine._optimize_weights(
            strategies,
            performance_scores,
            correlation_adjustments,
            None
        )

        # All should have at least minimum weight (0.01)
        for weight in weights.values():
            self.assertGreaterEqual(weight, 0.01)

    def test_current_weights_blending(self):
        """Test that current weights are used to minimize changes"""
        strategies = [
            {'strategy_id': 'strat_1', 'symbol': 'EURUSD'},
            {'strategy_id': 'strat_2', 'symbol': 'GBPUSD'}
        ]

        performance_scores = {
            'strat_1': 0.6,
            'strat_2': 0.4
        }

        correlation_adjustments = {
            'strat_1': 0.0,
            'strat_2': 0.0
        }

        # Current weights are close to optimal
        current_weights = {
            'strat_1': 0.55,
            'strat_2': 0.45
        }

        weights = self.engine._optimize_weights(
            strategies,
            performance_scores,
            correlation_adjustments,
            current_weights
        )

        # Weights should remain similar to current (below min_weight_change threshold)
        self.assertAlmostEqual(weights['strat_1'], 0.55, places=1)
        self.assertAlmostEqual(weights['strat_2'], 0.45, places=1)

    def test_correlation_penalty_applied(self):
        """Test that correlation penalties reduce weights"""
        # Use engine with higher max_single_weight to avoid capping
        engine = RebalancingEngine(max_single_strategy_weight=0.50)

        strategies = [
            {'strategy_id': 'strat_1', 'symbol': 'EURUSD'},
            {'strategy_id': 'strat_2', 'symbol': 'GBPUSD'},
            {'strategy_id': 'strat_3', 'symbol': 'USDJPY'}
        ]

        performance_scores = {
            'strat_1': 0.6,
            'strat_2': 0.6,
            'strat_3': 0.2
        }

        # strat_1 has correlation penalty, strat_2 doesn't
        correlation_adjustments = {
            'strat_1': -0.3,
            'strat_2': 0.0,
            'strat_3': 0.0
        }

        weights = engine._optimize_weights(
            strategies,
            performance_scores,
            correlation_adjustments,
            None
        )

        # strat_1 should have lower weight than strat_2 due to correlation penalty
        self.assertLess(weights['strat_1'], weights['strat_2'])

    def test_weights_sum_to_one(self):
        """Test that weights always sum to 1.0"""
        strategies = [
            {'strategy_id': f'strat_{i}', 'symbol': f'SYM{i}'}
            for i in range(5)
        ]

        performance_scores = {
            f'strat_{i}': 0.5 + (i * 0.1)
            for i in range(5)
        }

        correlation_adjustments = {
            f'strat_{i}': 0.0
            for i in range(5)
        }

        weights = self.engine._optimize_weights(
            strategies,
            performance_scores,
            correlation_adjustments,
            None
        )

        self.assertAlmostEqual(sum(weights.values()), 1.0, places=5)


class TestCalculatePortfolioRiskMetrics(unittest.TestCase):
    """Test portfolio risk metrics calculation"""

    def setUp(self):
        self.engine = RebalancingEngine()

    def test_herfindahl_index(self):
        """Test Herfindahl-Hirschman Index calculation"""
        allocations = [
            StrategyAllocation(
                strategy_id='strat_1',
                symbol='EURUSD',
                current_weight=0.50,
                target_weight=0.50,
                weight_change=0.0,
                performance_score=0.5,
                rationale='Test'
            ),
            StrategyAllocation(
                strategy_id='strat_2',
                symbol='GBPUSD',
                current_weight=0.30,
                target_weight=0.30,
                weight_change=0.0,
                performance_score=0.5,
                rationale='Test'
            ),
            StrategyAllocation(
                strategy_id='strat_3',
                symbol='USDJPY',
                current_weight=0.20,
                target_weight=0.20,
                weight_change=0.0,
                performance_score=0.5,
                rationale='Test'
            )
        ]

        metrics = self.engine._calculate_portfolio_risk_metrics(allocations)

        # HHI = 0.50^2 + 0.30^2 + 0.20^2 = 0.25 + 0.09 + 0.04 = 0.38
        self.assertAlmostEqual(metrics['herfindahl_index'], 0.38, places=2)

    def test_effective_number_of_strategies(self):
        """Test effective number of strategies calculation"""
        allocations = [
            StrategyAllocation(
                strategy_id=f'strat_{i}',
                symbol=f'SYM{i}',
                current_weight=0.25,
                target_weight=0.25,
                weight_change=0.0,
                performance_score=0.5,
                rationale='Test'
            )
            for i in range(4)  # Equal weights
        ]

        metrics = self.engine._calculate_portfolio_risk_metrics(allocations)

        # HHI = 4 * 0.25^2 = 0.25, effective_n = 1/0.25 = 4
        self.assertAlmostEqual(metrics['effective_strategies'], 4.0, places=1)

    def test_max_min_weights(self):
        """Test max and min weight tracking"""
        allocations = [
            StrategyAllocation(
                strategy_id=f'strat_{i}',
                symbol=f'SYM{i}',
                current_weight=0.0,
                target_weight=0.1 * (i + 1),
                weight_change=0.0,
                performance_score=0.5,
                rationale='Test'
            )
            for i in range(5)  # Weights: 0.1, 0.2, 0.3, 0.4, 0.5
        ]

        metrics = self.engine._calculate_portfolio_risk_metrics(allocations)

        self.assertAlmostEqual(metrics['max_single_weight'], 0.5, places=2)
        self.assertAlmostEqual(metrics['min_single_weight'], 0.1, places=2)

    def test_average_correlation(self):
        """Test average correlation calculation"""
        allocations = [
            StrategyAllocation(
                strategy_id='strat_1',
                symbol='EURUSD',
                current_weight=0.5,
                target_weight=0.5,
                weight_change=0.0,
                performance_score=0.5,
                rationale='Test'
            ),
            StrategyAllocation(
                strategy_id='strat_2',
                symbol='GBPUSD',
                current_weight=0.5,
                target_weight=0.5,
                weight_change=0.0,
                performance_score=0.5,
                rationale='Test'
            )
        ]

        correlation_matrix = {
            ('strat_1', 'strat_2'): 0.8,
            ('strat_2', 'strat_1'): 0.8
        }

        metrics = self.engine._calculate_portfolio_risk_metrics(
            allocations,
            correlation_matrix
        )

        self.assertAlmostEqual(metrics['avg_correlation'], 0.8, places=2)

    def test_empty_allocations(self):
        """Test with empty allocations"""
        metrics = self.engine._calculate_portfolio_risk_metrics([])

        self.assertEqual(metrics['herfindahl_index'], 0.0)
        self.assertEqual(metrics['effective_strategies'], 0.0)
        self.assertEqual(metrics['max_single_weight'], 0.0)
        self.assertEqual(metrics['min_single_weight'], 0.0)


class TestCalculateOptimalWeights(unittest.TestCase):
    """Test the main calculate_optimal_weights method"""

    def setUp(self):
        self.engine = RebalancingEngine()

    def test_basic_rebalancing(self):
        """Test basic rebalancing calculation"""
        strategies = [
            {
                'strategy_id': 'strat_1',
                'symbol': 'EURUSD',
                'enabled': True,
                'metrics': {
                    'win_rate': 0.65,
                    'profit_factor': 2.0,
                    'sharpe_ratio': 1.5,
                    'max_drawdown': -0.08,
                    'total_trades': 100
                }
            },
            {
                'strategy_id': 'strat_2',
                'symbol': 'GBPUSD',
                'enabled': True,
                'metrics': {
                    'win_rate': 0.55,
                    'profit_factor': 1.5,
                    'sharpe_ratio': 1.0,
                    'max_drawdown': -0.12,
                    'total_trades': 80
                }
            }
        ]

        recommendation = self.engine.calculate_optimal_weights(
            strategies,
            correlation_matrix=None,
            current_weights=None,
            trigger=RebalanceTrigger.SCHEDULED
        )

        self.assertIsInstance(recommendation, RebalanceRecommendation)
        self.assertEqual(recommendation.total_strategies, 2)
        self.assertEqual(len(recommendation.allocations), 2)

        # Weights should sum to 1.0
        total_weight = sum(alloc.target_weight for alloc in recommendation.allocations)
        self.assertAlmostEqual(total_weight, 1.0, places=5)

    def test_filter_disabled_strategies(self):
        """Test that disabled strategies are filtered out"""
        strategies = [
            {
                'strategy_id': 'strat_1',
                'symbol': 'EURUSD',
                'enabled': True,
                'metrics': {'total_trades': 50, 'win_rate': 0.6}
            },
            {
                'strategy_id': 'strat_2',
                'symbol': 'GBPUSD',
                'enabled': False,  # Disabled
                'metrics': {'total_trades': 50, 'win_rate': 0.6}
            }
        ]

        recommendation = self.engine.calculate_optimal_weights(strategies)

        # Only strat_1 should have non-zero target weight
        strat_1_alloc = next(a for a in recommendation.allocations if a.strategy_id == 'strat_1')
        strat_2_alloc = next(a for a in recommendation.allocations if a.strategy_id == 'strat_2')

        self.assertGreater(strat_1_alloc.target_weight, 0.0)
        self.assertEqual(strat_2_alloc.target_weight, 0.0)

    def test_filter_insufficient_trades(self):
        """Test that strategies with insufficient trades keep current weight"""
        strategies = [
            {
                'strategy_id': 'strat_1',
                'symbol': 'EURUSD',
                'enabled': True,
                'metrics': {'total_trades': 100, 'win_rate': 0.6}
            },
            {
                'strategy_id': 'strat_2',
                'symbol': 'GBPUSD',
                'enabled': True,
                'metrics': {'total_trades': 10, 'win_rate': 0.6}  # Below min_trades
            }
        ]

        # Provide current_weights with strat_2 having zero weight
        current_weights = {'strat_1': 1.0, 'strat_2': 0.0}

        recommendation = self.engine.calculate_optimal_weights(
            strategies,
            current_weights=current_weights
        )

        # strat_2 should keep its current zero weight (insufficient trades)
        strat_2_alloc = next(a for a in recommendation.allocations if a.strategy_id == 'strat_2')
        self.assertEqual(strat_2_alloc.target_weight, 0.0)

    def test_no_valid_strategies(self):
        """Test handling when no strategies are valid"""
        strategies = [
            {
                'strategy_id': 'strat_1',
                'symbol': 'EURUSD',
                'enabled': True,
                'metrics': {'total_trades': 5, 'win_rate': 0.6}  # Too few trades
            }
        ]

        recommendation = self.engine.calculate_optimal_weights(strategies)

        self.assertEqual(recommendation.strategies_adjusted, 0)
        self.assertIn("No strategies with sufficient data", recommendation.rationale)

    def test_with_correlation_matrix(self):
        """Test rebalancing with correlation matrix"""
        strategies = [
            {
                'strategy_id': 'strat_1',
                'symbol': 'EURUSD',
                'enabled': True,
                'metrics': {'total_trades': 50, 'win_rate': 0.6, 'profit_factor': 2.0}
            },
            {
                'strategy_id': 'strat_2',
                'symbol': 'GBPUSD',
                'enabled': True,
                'metrics': {'total_trades': 50, 'win_rate': 0.6, 'profit_factor': 2.0}
            }
        ]

        # High correlation
        correlation_matrix = {
            ('strat_1', 'strat_2'): 0.9,
            ('strat_2', 'strat_1'): 0.9
        }

        recommendation = self.engine.calculate_optimal_weights(
            strategies,
            correlation_matrix=correlation_matrix
        )

        # Should have correlation adjustments
        self.assertIsInstance(recommendation.correlation_adjustments, dict)
        self.assertIn('strat_1', recommendation.correlation_adjustments)
        self.assertIn('strat_2', recommendation.correlation_adjustments)

    def test_with_current_weights(self):
        """Test rebalancing with current weights provided"""
        strategies = [
            {
                'strategy_id': 'strat_1',
                'symbol': 'EURUSD',
                'enabled': True,
                'metrics': {'total_trades': 50, 'win_rate': 0.6}
            },
            {
                'strategy_id': 'strat_2',
                'symbol': 'GBPUSD',
                'enabled': True,
                'metrics': {'total_trades': 50, 'win_rate': 0.6}
            }
        ]

        current_weights = {
            'strat_1': 0.7,
            'strat_2': 0.3
        }

        recommendation = self.engine.calculate_optimal_weights(
            strategies,
            current_weights=current_weights
        )

        # Current weights should be reflected in allocations
        strat_1_alloc = next(a for a in recommendation.allocations if a.strategy_id == 'strat_1')
        strat_2_alloc = next(a for a in recommendation.allocations if a.strategy_id == 'strat_2')

        self.assertEqual(strat_1_alloc.current_weight, 0.7)
        self.assertEqual(strat_2_alloc.current_weight, 0.3)

    def test_equal_weights_without_current(self):
        """Test that equal weights are used when current_weights not provided"""
        strategies = [
            {
                'strategy_id': 'strat_1',
                'symbol': 'EURUSD',
                'enabled': True,
                'metrics': {'total_trades': 50, 'win_rate': 0.6}
            },
            {
                'strategy_id': 'strat_2',
                'symbol': 'GBPUSD',
                'enabled': True,
                'metrics': {'total_trades': 50, 'win_rate': 0.6}
            }
        ]

        recommendation = self.engine.calculate_optimal_weights(
            strategies,
            current_weights=None
        )

        # Both should have equal current weights (0.5 each)
        for alloc in recommendation.allocations:
            self.assertEqual(alloc.current_weight, 0.5)

    def test_strategies_adjusted_count(self):
        """Test that strategies_adjusted counts significant changes"""
        # Use engine with lower min_weight_change to count adjustments
        engine = RebalancingEngine(
            min_weight_change=0.01,
            max_single_strategy_weight=0.80  # Higher to allow more differentiation
        )

        strategies = [
            {
                'strategy_id': 'strat_1',
                'symbol': 'EURUSD',
                'enabled': True,
                'portfolio_id': 'test',
                'metrics': {
                    'total_trades': 50,
                    'win_rate': 0.80,
                    'profit_factor': 4.0,
                    'sharpe_ratio': 3.0,
                    'max_drawdown': 0.02
                }
            },
            {
                'strategy_id': 'strat_2',
                'symbol': 'GBPUSD',
                'enabled': True,
                'portfolio_id': 'test',
                'metrics': {
                    'total_trades': 50,
                    'win_rate': 0.45,
                    'profit_factor': 0.8,
                    'sharpe_ratio': -1.0,
                    'max_drawdown': 0.30
                }
            }
        ]

        recommendation = engine.calculate_optimal_weights(
            strategies,
            current_weights={'strat_1': 0.5, 'strat_2': 0.5}
        )

        # At least one strategy should have significant adjustment
        # (very different performance leads to different optimal weights)
        self.assertGreater(recommendation.strategies_adjusted, 0)

    def test_estimated_cost_calculation(self):
        """Test that transaction cost is estimated"""
        strategies = [
            {
                'strategy_id': 'strat_1',
                'symbol': 'EURUSD',
                'enabled': True,
                'metrics': {'total_trades': 50, 'win_rate': 0.6}
            },
            {
                'strategy_id': 'strat_2',
                'symbol': 'GBPUSD',
                'enabled': True,
                'metrics': {'total_trades': 50, 'win_rate': 0.6}
            }
        ]

        recommendation = self.engine.calculate_optimal_weights(
            strategies,
            current_weights={'strat_1': 0.5, 'strat_2': 0.5}
        )

        # Cost should be calculated
        self.assertIsInstance(recommendation.estimated_cost, float)
        self.assertGreaterEqual(recommendation.estimated_cost, 0.0)


class TestShouldRebalance(unittest.TestCase):
    """Test should_rebalance decision logic"""

    def setUp(self):
        self.engine = RebalancingEngine()

    def test_no_strategies_adjusted(self):
        """Test that rebalancing is not needed when no adjustments"""
        recommendation = RebalanceRecommendation(
            portfolio_id='test',
            rebalance_type=RebalanceTrigger.SCHEDULED,
            timestamp='2024-01-01',
            total_strategies=2,
            strategies_adjusted=0,
            allocations=[]
        )

        result = self.engine.should_rebalance(recommendation)
        self.assertFalse(result)

    def test_cost_too_high(self):
        """Test that high costs prevent rebalancing"""
        # Create a recommendation with high estimated cost
        allocations = [
            StrategyAllocation(
                strategy_id='strat_1',
                symbol='EURUSD',
                current_weight=0.0,
                target_weight=0.5,
                weight_change=0.5,
                performance_score=0.5,
                rationale='Test'
            ),
            StrategyAllocation(
                strategy_id='strat_2',
                symbol='GBPUSD',
                current_weight=0.5,
                target_weight=0.0,
                weight_change=-0.5,
                performance_score=0.5,
                rationale='Test'
            )
        ]

        recommendation = RebalanceRecommendation(
            portfolio_id='test',
            rebalance_type=RebalanceTrigger.SCHEDULED,
            timestamp='2024-01-01',
            total_strategies=2,
            strategies_adjusted=2,
            allocations=allocations,
            estimated_cost=0.03  # 3% - above 2% threshold
        )

        result = self.engine.should_rebalance(recommendation)
        self.assertFalse(result)

    def test_concentration_too_high(self):
        """Test that excessive concentration prevents rebalancing"""
        allocations = [
            StrategyAllocation(
                strategy_id='strat_1',
                symbol='EURUSD',
                current_weight=0.2,
                target_weight=0.7,
                weight_change=0.5,
                performance_score=0.5,
                rationale='Test'
            )
        ]

        recommendation = RebalanceRecommendation(
            portfolio_id='test',
            rebalance_type=RebalanceTrigger.SCHEDULED,
            timestamp='2024-01-01',
            total_strategies=1,
            strategies_adjusted=1,
            allocations=allocations,
            risk_metrics={'herfindahl_index': 0.49},  # 0.7^2 = 0.49 > 0.40 threshold
            estimated_cost=0.001
        )

        result = self.engine.should_rebalance(recommendation)
        self.assertFalse(result)

    def test_valid_rebalancing(self):
        """Test that valid rebalancing is approved"""
        allocations = [
            StrategyAllocation(
                strategy_id='strat_1',
                symbol='EURUSD',
                current_weight=0.4,
                target_weight=0.6,
                weight_change=0.2,
                performance_score=0.5,
                rationale='Test'
            )
        ]

        recommendation = RebalanceRecommendation(
            portfolio_id='test',
            rebalance_type=RebalanceTrigger.SCHEDULED,
            timestamp='2024-01-01',
            total_strategies=2,
            strategies_adjusted=1,
            allocations=allocations,
            risk_metrics={'herfindahl_index': 0.36},  # Below threshold
            estimated_cost=0.005  # Below threshold
        )

        result = self.engine.should_rebalance(recommendation)
        self.assertTrue(result)


class TestApplyRebalancing(unittest.TestCase):
    """Test apply_rebalancing method"""

    def setUp(self):
        self.engine = RebalancingEngine()

    def test_apply_weight_updates(self):
        """Test that weights are updated in config"""
        portfolio_config = {
            'strategies': [
                {
                    'strategy_id': 'strat_1',
                    'symbol': 'EURUSD',
                    'weight': 0.5,
                    'enabled': True
                },
                {
                    'strategy_id': 'strat_2',
                    'symbol': 'GBPUSD',
                    'weight': 0.5,
                    'enabled': True
                }
            ]
        }

        recommendation = RebalanceRecommendation(
            portfolio_id='test',
            rebalance_type=RebalanceTrigger.SCHEDULED,
            timestamp='2024-01-01',
            total_strategies=2,
            strategies_adjusted=2,
            allocations=[
                StrategyAllocation(
                    strategy_id='strat_1',
                    symbol='EURUSD',
                    current_weight=0.5,
                    target_weight=0.7,
                    weight_change=0.2,
                    performance_score=0.5,
                    rationale='Test'
                ),
                StrategyAllocation(
                    strategy_id='strat_2',
                    symbol='GBPUSD',
                    current_weight=0.5,
                    target_weight=0.3,
                    weight_change=-0.2,
                    performance_score=0.5,
                    rationale='Test'
                )
            ]
        )

        updated_config = self.engine.apply_rebalancing(recommendation, portfolio_config)

        # Check weights were updated
        strat_1 = next(s for s in updated_config['strategies'] if s['strategy_id'] == 'strat_1')
        strat_2 = next(s for s in updated_config['strategies'] if s['strategy_id'] == 'strat_2')

        self.assertEqual(strat_1['weight'], 0.7)
        self.assertEqual(strat_2['weight'], 0.3)

    def test_disable_zero_weight_strategies(self):
        """Test that strategies with zero weight are disabled"""
        portfolio_config = {
            'strategies': [
                {
                    'strategy_id': 'strat_1',
                    'symbol': 'EURUSD',
                    'weight': 0.5,
                    'enabled': True
                }
            ]
        }

        recommendation = RebalanceRecommendation(
            portfolio_id='test',
            rebalance_type=RebalanceTrigger.SCHEDULED,
            timestamp='2024-01-01',
            total_strategies=1,
            strategies_adjusted=1,
            allocations=[
                StrategyAllocation(
                    strategy_id='strat_1',
                    symbol='EURUSD',
                    current_weight=0.5,
                    target_weight=0.0,  # Set to zero
                    weight_change=-0.5,
                    performance_score=0.5,
                    rationale='Test'
                )
            ]
        )

        updated_config = self.engine.apply_rebalancing(recommendation, portfolio_config)

        # Strategy should be disabled
        strat_1 = updated_config['strategies'][0]
        self.assertFalse(strat_1['enabled'])

    def test_original_config_not_modified(self):
        """Test that original config is not modified (deep copy)"""
        portfolio_config = {
            'strategies': [
                {
                    'strategy_id': 'strat_1',
                    'symbol': 'EURUSD',
                    'weight': 0.5,
                    'enabled': True
                }
            ]
        }

        original_weight = portfolio_config['strategies'][0]['weight']

        recommendation = RebalanceRecommendation(
            portfolio_id='test',
            rebalance_type=RebalanceTrigger.SCHEDULED,
            timestamp='2024-01-01',
            total_strategies=1,
            strategies_adjusted=1,
            allocations=[
                StrategyAllocation(
                    strategy_id='strat_1',
                    symbol='EURUSD',
                    current_weight=0.5,
                    target_weight=0.8,
                    weight_change=0.3,
                    performance_score=0.5,
                    rationale='Test'
                )
            ]
        )

        updated_config = self.engine.apply_rebalancing(recommendation, portfolio_config)

        # Original config should be unchanged
        self.assertEqual(portfolio_config['strategies'][0]['weight'], original_weight)
        # Updated config should have new weight
        self.assertEqual(updated_config['strategies'][0]['weight'], 0.8)


class TestRebalanceRecommendationSummary(unittest.TestCase):
    """Test RebalanceRecommendation.get_summary method"""

    def test_summary_format(self):
        """Test that summary is properly formatted"""
        recommendation = RebalanceRecommendation(
            portfolio_id='test_portfolio',
            rebalance_type=RebalanceTrigger.THRESHOLD,
            timestamp='2024-01-15T10:30:00',
            total_strategies=3,
            strategies_adjusted=2,
            allocations=[
                StrategyAllocation(
                    strategy_id='strat_1',
                    symbol='EURUSD',
                    current_weight=0.4,
                    target_weight=0.6,
                    weight_change=0.2,
                    performance_score=0.7,
                    rationale='Excellent performance'
                ),
                StrategyAllocation(
                    strategy_id='strat_2',
                    symbol='GBPUSD',
                    current_weight=0.3,
                    target_weight=0.2,
                    weight_change=-0.1,
                    performance_score=0.4,
                    rationale='Moderate performance'
                ),
                StrategyAllocation(
                    strategy_id='strat_3',
                    symbol='USDJPY',
                    current_weight=0.3,
                    target_weight=0.3,
                    weight_change=0.0,
                    performance_score=0.5,
                    rationale='No change'
                )
            ],
            rationale='Performance-based rebalancing',
            estimated_cost=0.005
        )

        summary = recommendation.get_summary()

        # Check key elements are in summary
        self.assertIn('test_portfolio', summary)
        self.assertIn('threshold', summary)
        self.assertIn('2/3', summary)  # strategies_adjusted/total_strategies
        self.assertIn('0.50%', summary)  # estimated cost
        self.assertIn('strat_1', summary)
        self.assertIn('↑', summary)  # Increase indicator
        self.assertIn('↓', summary)  # Decrease indicator
        # strat_3 should not appear (no significant change)
        self.assertNotIn('strat_3', summary)

    def test_summary_with_rationale(self):
        """Test that overall rationale is included"""
        recommendation = RebalanceRecommendation(
            portfolio_id='test',
            rebalance_type=RebalanceTrigger.SCHEDULED,
            timestamp='2024-01-01',
            total_strategies=1,
            strategies_adjusted=1,
            allocations=[],
            rationale='Test rationale for rebalancing'
        )

        summary = recommendation.get_summary()

        self.assertIn('Rationale:', summary)
        self.assertIn('Test rationale for rebalancing', summary)


if __name__ == '__main__':
    unittest.main()
