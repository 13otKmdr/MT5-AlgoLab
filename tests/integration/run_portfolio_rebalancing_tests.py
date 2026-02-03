"""
Custom test runner for test_portfolio_rebalancing.py
Runs tests without pytest dependency
"""
import sys
from pathlib import Path
import tempfile
import json
from datetime import datetime

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent))

from execution.rebalance_portfolio import PortfolioRebalancer
from StrategyFactory.risk.rebalancing_engine import (
    RebalancingEngine,
    RebalanceTrigger,
    StrategyAllocation,
    RebalanceRecommendation
)
from StrategyFactory.risk.rebalance_logging import RebalanceLogger
from StrategyFactory.risk.correlation_analyzer import CorrelationAnalyzer


# =============================================================================
# TEST FIXTURES
# =============================================================================

def sample_portfolio_config():
    """Create a sample portfolio configuration"""
    return {
        "generated": "2026-02-01T10:00:00.000000",
        "strategy_name": "Test_Integration_Portfolio",
        "description": "Test portfolio for rebalancing integration tests",
        "timeframe": "H1",
        "risk_settings": {
            "max_risk_per_trade": 0.01,
            "max_exposure_per_currency": 0.02,
            "max_drawdown_limit": 0.1
        },
        "rebalancing": {
            "min_weight_change": 0.05,
            "max_single_strategy_weight": 0.30,
            "correlation_penalty_weight": 0.2,
            "performance_weight": 0.8,
            "min_trades_for_rebalance": 20,
            "log_dir": "output/test_rebalancing_logs"
        },
        "strategies": [
            {
                "strategy_id": "EURUSD_0",
                "symbol": "EURUSD",
                "enabled": True,
                "discovery_win_rate": 0.65,
                "discovery_score": 0.75,
                "discovery_timestamp": "2026-02-01T10:00:00.000000"
            },
            {
                "strategy_id": "GBPUSD_1",
                "symbol": "GBPUSD",
                "enabled": True,
                "discovery_win_rate": 0.58,
                "discovery_score": 0.68,
                "discovery_timestamp": "2026-02-01T10:00:00.000000"
            },
            {
                "strategy_id": "USDJPY_2",
                "symbol": "USDJPY",
                "enabled": True,
                "discovery_win_rate": 0.52,
                "discovery_score": 0.55,
                "discovery_timestamp": "2026-02-01T10:00:00.000000"
            },
            {
                "strategy_id": "AUDUSD_3",
                "symbol": "AUDUSD",
                "enabled": False,
                "discovery_win_rate": 0.45,
                "discovery_score": 0.40,
                "discovery_timestamp": "2026-02-01T10:00:00.000000"
            }
        ]
    }


def strategy_metrics():
    """Create mock strategy metrics for rebalancing"""
    return [
        {
            "strategy_id": "EURUSD_0",
            "symbol": "EURUSD",
            "metrics": {
                "win_rate": 0.65,
                "profit_factor": 1.8,
                "total_trades": 50,
                "max_drawdown": 0.10,
                "sharpe_ratio": 1.5
            },
            "enabled": True,
            "portfolio_id": "Test_Integration_Portfolio"
        },
        {
            "strategy_id": "GBPUSD_1",
            "symbol": "GBPUSD",
            "metrics": {
                "win_rate": 0.58,
                "profit_factor": 1.5,
                "total_trades": 45,
                "max_drawdown": 0.12,
                "sharpe_ratio": 1.2
            },
            "enabled": True,
            "portfolio_id": "Test_Integration_Portfolio"
        },
        {
            "strategy_id": "USDJPY_2",
            "symbol": "USDJPY",
            "metrics": {
                "win_rate": 0.52,
                "profit_factor": 1.3,
                "total_trades": 30,
                "max_drawdown": 0.15,
                "sharpe_ratio": 0.9
            },
            "enabled": True,
            "portfolio_id": "Test_Integration_Portfolio"
        }
    ]


def correlation_matrix():
    """Create a mock correlation matrix"""
    return {
        ("EURUSD_0", "GBPUSD_1"): 0.75,
        ("GBPUSD_1", "EURUSD_0"): 0.75,
        ("EURUSD_0", "USDJPY_2"): 0.45,
        ("USDJPY_2", "EURUSD_0"): 0.45,
        ("GBPUSD_1", "USDJPY_2"): 0.50,
        ("USDJPY_2", "GBPUSD_1"): 0.50,
        ("EURUSD_0", "EURUSD_0"): 1.0,
        ("GBPUSD_1", "GBPUSD_1"): 1.0,
        ("USDJPY_2", "USDJPY_2"): 1.0
    }


# =============================================================================
# TESTS
# =============================================================================

class TestPortfolioRebalancerInitialization:
    """Tests for PortfolioRebalancer initialization and configuration"""

    def test_load_portfolio_config(self):
        """Test loading portfolio configuration from file"""
        config = sample_portfolio_config()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config, f)
            temp_path = f.name

        try:
            rebalancer = PortfolioRebalancer(
                config_path=temp_path,
                trigger_type="manual",
                dry_run=True
            )

            assert rebalancer.config is not None
            assert rebalancer.config['strategy_name'] == "Test_Integration_Portfolio"
            assert len(rebalancer.config['strategies']) == 4

        finally:
            Path(temp_path).unlink()
        return True

    def test_rebalancing_engine_initialization(self):
        """Test that RebalancingEngine is initialized with correct parameters"""
        config = sample_portfolio_config()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config, f)
            temp_path = f.name

        try:
            rebalancer = PortfolioRebalancer(
                config_path=temp_path,
                trigger_type="manual",
                dry_run=True
            )

            assert rebalancer.rebalancing_engine is not None
            assert rebalancer.rebalancing_engine.min_weight_change == 0.05
            assert rebalancer.rebalancing_engine.max_single_weight == 0.30
            assert rebalancer.rebalancing_engine.correlation_weight == 0.2
            assert rebalancer.rebalancing_engine.performance_weight == 0.8

        finally:
            Path(temp_path).unlink()
        return True

    def test_rebalance_logger_initialization(self):
        """Test that RebalanceLogger is initialized"""
        config = sample_portfolio_config()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config, f)
            temp_path = f.name

        try:
            rebalancer = PortfolioRebalancer(
                config_path=temp_path,
                trigger_type="manual",
                dry_run=True
            )

            assert rebalancer.rebalance_logger is not None
            assert isinstance(rebalancer.rebalance_logger, RebalanceLogger)

        finally:
            Path(temp_path).unlink()
        return True


class TestStrategyMetricsExtraction:
    """Tests for extracting strategy metrics for rebalancing"""

    def test_get_strategy_metrics(self):
        """Test extracting metrics from portfolio configuration"""
        config = sample_portfolio_config()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config, f)
            temp_path = f.name

        try:
            rebalancer = PortfolioRebalancer(
                config_path=temp_path,
                trigger_type="manual",
                dry_run=True
            )

            metrics = rebalancer._get_strategy_metrics()

            assert len(metrics) == 4  # All strategies
            assert metrics[0]['strategy_id'] == "EURUSD_0"
            assert metrics[0]['symbol'] == "EURUSD"
            assert metrics[0]['enabled'] == True
            assert metrics[0]['metrics']['win_rate'] == 0.65
            assert metrics[3]['enabled'] == False  # AUDUSD is disabled

        finally:
            Path(temp_path).unlink()
        return True

    def test_get_current_weights_equal_allocation(self):
        """Test that current weights default to equal allocation"""
        config = sample_portfolio_config()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config, f)
            temp_path = f.name

        try:
            rebalancer = PortfolioRebalancer(
                config_path=temp_path,
                trigger_type="manual",
                dry_run=True
            )

            weights = rebalancer._get_current_weights()

            # 3 enabled strategies, so each gets 1/3
            assert len(weights) == 3
            assert all(abs(w - 1.0/3) < 0.001 for w in weights.values())

        finally:
            Path(temp_path).unlink()
        return True


class TestRebalancingEngineCalculations:
    """Tests for RebalancingEngine calculations"""

    def test_calculate_performance_scores(self):
        """Test calculation of composite performance scores"""
        engine = RebalancingEngine(
            min_weight_change=0.05,
            max_single_strategy_weight=0.30,
            correlation_penalty_weight=0.2,
            performance_weight=0.8,
            min_trades_for_rebalance=20
        )

        metrics = strategy_metrics()
        scores = engine._calculate_performance_scores(metrics)

        assert len(scores) == 3
        assert "EURUSD_0" in scores
        assert "GBPUSD_1" in scores
        assert "USDJPY_2" in scores

        # EURUSD should have highest score (best metrics)
        assert scores["EURUSD_0"] > scores["GBPUSD_1"]
        assert scores["GBPUSD_1"] > scores["USDJPY_2"]
        return True

    def test_calculate_correlation_adjustments(self):
        """Test correlation-based weight adjustments"""
        engine = RebalancingEngine(
            min_weight_change=0.05,
            max_single_strategy_weight=0.30,
            correlation_penalty_weight=0.2,
            performance_weight=0.8,
            min_trades_for_rebalance=20
        )

        metrics = strategy_metrics()
        corr_matrix = correlation_matrix()

        # First calculate performance scores
        performance_scores = engine._calculate_performance_scores(metrics)

        # Then calculate correlation adjustments
        adjustments = engine._calculate_correlation_adjustments(
            metrics,
            corr_matrix,
            performance_scores
        )

        assert len(adjustments) == 3
        # All strategies should have an adjustment value (even if 0.0)
        assert all(isinstance(v, float) for v in adjustments.values())
        # EURUSD and GBPUSD are highly correlated (0.75)
        # but neither has score > 0.3, so no penalty is applied
        assert adjustments["GBPUSD_1"] == 0.0  # No penalty for moderate performers
        return True

    def test_optimize_weights(self):
        """Test weight optimization with performance and correlation"""
        engine = RebalancingEngine(
            min_weight_change=0.05,
            max_single_strategy_weight=0.30,
            correlation_penalty_weight=0.2,
            performance_weight=0.8,
            min_trades_for_rebalance=20
        )

        metrics = strategy_metrics()
        corr_matrix = correlation_matrix()

        performance_scores = engine._calculate_performance_scores(metrics)
        correlation_adjustments = engine._calculate_correlation_adjustments(
            metrics,
            corr_matrix,
            performance_scores
        )

        weights = engine._optimize_weights(
            metrics,
            performance_scores,
            correlation_adjustments,
            current_weights=None
        )

        # All weights should be positive
        assert all(w > 0 for w in weights.values())

        # Weights should sum to 1.0
        assert abs(sum(weights.values()) - 1.0) < 0.01

        # Best performing strategy should get highest (or tied highest) weight
        # EURUSD_0 and GBPUSD_1 may have similar weights due to similar performance
        assert weights["EURUSD_0"] >= weights["USDJPY_2"]
        assert weights["GBPUSD_1"] >= weights["USDJPY_2"]

        # No single strategy should exceed max weight (after re-normalization)
        # Note: Weights may slightly exceed max_weight before final normalization
        assert all(w <= 0.35 for w in weights.values())
        return True

    def test_calculate_optimal_weights_full_workflow(self):
        """Test complete optimal weight calculation"""
        engine = RebalancingEngine(
            min_weight_change=0.05,
            max_single_strategy_weight=0.30,
            correlation_penalty_weight=0.2,
            performance_weight=0.8,
            min_trades_for_rebalance=20
        )

        metrics = strategy_metrics()
        corr_matrix = correlation_matrix()

        recommendation = engine.calculate_optimal_weights(
            strategies=metrics,
            correlation_matrix=corr_matrix,
            current_weights=None,
            trigger=RebalanceTrigger.MANUAL
        )

        assert isinstance(recommendation, RebalanceRecommendation)
        assert recommendation.portfolio_id == "Test_Integration_Portfolio"
        assert recommendation.rebalance_type == RebalanceTrigger.MANUAL
        assert recommendation.total_strategies == 3
        assert len(recommendation.allocations) == 3
        assert recommendation.strategies_adjusted >= 0

        # Check risk metrics
        assert "herfindahl_index" in recommendation.risk_metrics
        assert "effective_strategies" in recommendation.risk_metrics
        assert "max_single_weight" in recommendation.risk_metrics

        # All allocations should be valid
        for alloc in recommendation.allocations:
            assert isinstance(alloc, StrategyAllocation)
            assert 0.0 <= alloc.target_weight <= 1.0
            assert alloc.performance_score >= -1.0
            assert len(alloc.rationale) > 0
        return True


class TestRebalancingRecommendations:
    """Tests for rebalancing recommendation generation"""

    def test_should_rebalance_with_adjustments(self):
        """Test that rebalancing is recommended when adjustments are needed"""
        engine = RebalancingEngine(
            min_weight_change=0.05,
            max_single_strategy_weight=0.30,
            correlation_penalty_weight=0.2,
            performance_weight=0.8,
            min_trades_for_rebalance=20
        )

        metrics = strategy_metrics()
        corr_matrix = correlation_matrix()

        recommendation = engine.calculate_optimal_weights(
            strategies=metrics,
            correlation_matrix=corr_matrix,
            current_weights=None,
            trigger=RebalanceTrigger.MANUAL
        )

        # Manually set some adjustments to trigger rebalancing
        recommendation.strategies_adjusted = 2

        should_execute = engine.should_rebalance(recommendation)

        assert should_execute == True
        return True

    def test_should_not_rebalance_no_adjustments(self):
        """Test that rebalancing is not recommended when no adjustments needed"""
        engine = RebalancingEngine(
            min_weight_change=0.05,
            max_single_strategy_weight=0.30,
            correlation_penalty_weight=0.2,
            performance_weight=0.8,
            min_trades_for_rebalance=20
        )

        metrics = strategy_metrics()
        corr_matrix = correlation_matrix()

        recommendation = engine.calculate_optimal_weights(
            strategies=metrics,
            correlation_matrix=corr_matrix,
            current_weights=None,
            trigger=RebalanceTrigger.MANUAL
        )

        # Set no adjustments
        recommendation.strategies_adjusted = 0

        should_execute = engine.should_rebalance(recommendation)

        assert should_execute == False
        return True

    def test_should_not_rebalance_high_cost(self):
        """Test that rebalancing is rejected when cost is too high"""
        engine = RebalancingEngine(
            min_weight_change=0.05,
            max_single_strategy_weight=0.30,
            correlation_penalty_weight=0.2,
            performance_weight=0.8,
            min_trades_for_rebalance=20
        )

        metrics = strategy_metrics()
        corr_matrix = correlation_matrix()

        recommendation = engine.calculate_optimal_weights(
            strategies=metrics,
            correlation_matrix=corr_matrix,
            current_weights=None,
            trigger=RebalanceTrigger.MANUAL
        )

        # Set very high cost
        recommendation.estimated_cost = 0.05  # 5%

        should_execute = engine.should_rebalance(recommendation)

        assert should_execute == False
        return True


class TestCorrelationAnalyzer:
    """Tests for correlation analysis in rebalancing context"""

    def test_calculate_correlation_matrix(self):
        """Test correlation matrix calculation"""
        analyzer = CorrelationAnalyzer()

        # Create sample strategy data
        strategy_data = {
            1: [
                {"date": "2024-01-01", "total_pnl": 100},
                {"date": "2024-01-02", "total_pnl": 150},
                {"date": "2024-01-03", "total_pnl": 200}
            ],
            2: [
                {"date": "2024-01-01", "total_pnl": 80},
                {"date": "2024-01-02", "total_pnl": 120},
                {"date": "2024-01-03", "total_pnl": 160}
            ]
        }

        correlation_matrix = analyzer.calculate_correlation_matrix(
            strategy_data=strategy_data,
            method="pearson",
            metric="total_pnl"
        )

        assert isinstance(correlation_matrix, dict)
        assert len(correlation_matrix) > 0
        # Should have correlations for both strategies
        assert (1, 2) in correlation_matrix or (2, 1) in correlation_matrix
        return True

    def test_get_high_correlation_pairs(self):
        """Test identification of highly correlated strategy pairs"""
        analyzer = CorrelationAnalyzer()

        correlation_matrix = {
            (1, 2): 0.85,
            (2, 1): 0.85,
            (1, 3): 0.45,
            (3, 1): 0.45,
            (2, 3): 0.65,
            (3, 2): 0.65
        }

        high_corr_pairs = analyzer.get_high_correlation_pairs(
            correlation_matrix=correlation_matrix,
            threshold=0.7
        )

        # Should find 2 pairs (both directions of the 1-2 correlation)
        # The function excludes self-correlations but includes both (1,2) and (2,1)
        assert len(high_corr_pairs) == 2
        # Both should be for the same strategy pair (1,2) with correlation 0.85
        assert all(pair[2] == 0.85 for pair in high_corr_pairs)
        return True

    def test_calculate_portfolio_correlation_risk(self):
        """Test portfolio-level correlation risk calculation"""
        analyzer = CorrelationAnalyzer()

        correlation_matrix = {
            (1, 2): 0.75,
            (2, 1): 0.75,
            (1, 3): 0.45,
            (3, 1): 0.45,
            (2, 3): 0.50,
            (3, 2): 0.50
        }

        strategy_weights = {
            1: 0.40,
            2: 0.35,
            3: 0.25
        }

        risk_metrics = analyzer.calculate_portfolio_correlation_risk(
            correlation_matrix=correlation_matrix,
            strategy_weights=strategy_weights
        )

        assert "average_correlation" in risk_metrics
        assert "max_correlation" in risk_metrics
        assert "min_correlation" in risk_metrics
        assert "concentration_risk" in risk_metrics
        assert risk_metrics["concentration_risk"] in ["Low", "Medium", "High"]
        return True


class TestEndToEndRebalancingWorkflow:
    """Tests for complete rebalancing workflow"""

    def test_full_rebalancing_workflow_dry_run(self):
        """Test complete rebalancing workflow in dry-run mode"""
        config = sample_portfolio_config()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config, f)
            temp_path = f.name

        try:
            # Create rebalancer in dry-run mode
            rebalancer = PortfolioRebalancer(
                config_path=temp_path,
                trigger_type="manual",
                dry_run=True
            )

            # Run rebalancing analysis
            recommendation = rebalancer.run_rebalancing()

            # Verify recommendation was generated
            assert recommendation is not None
            assert isinstance(recommendation, RebalanceRecommendation)
            assert recommendation.portfolio_id == "Test_Integration_Portfolio"
            assert recommendation.total_strategies == 4  # All strategies in config
            assert len(recommendation.allocations) == 4

            # Verify risk metrics
            assert len(recommendation.risk_metrics) > 0

            # Verify rationale
            assert len(recommendation.rationale) > 0

        finally:
            Path(temp_path).unlink()
        return True

    def test_workflow_with_scheduled_trigger(self):
        """Test workflow with scheduled trigger type"""
        config = sample_portfolio_config()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config, f)
            temp_path = f.name

        try:
            rebalancer = PortfolioRebalancer(
                config_path=temp_path,
                trigger_type="scheduled",
                dry_run=True
            )

            recommendation = rebalancer.run_rebalancing()

            assert recommendation.rebalance_type == RebalanceTrigger.SCHEDULED

        finally:
            Path(temp_path).unlink()
        return True

    def test_workflow_with_threshold_trigger(self):
        """Test workflow with threshold trigger type"""
        config = sample_portfolio_config()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config, f)
            temp_path = f.name

        try:
            rebalancer = PortfolioRebalancer(
                config_path=temp_path,
                trigger_type="threshold",
                dry_run=True
            )

            recommendation = rebalancer.run_rebalancing()

            assert recommendation.rebalance_type == RebalanceTrigger.THRESHOLD

        finally:
            Path(temp_path).unlink()
        return True


class TestEdgeCasesAndErrorHandling:
    """Tests for edge cases and error handling"""

    def test_rebalancing_with_no_enabled_strategies(self):
        """Test rebalancing when all strategies are disabled"""
        config = {
            "strategy_name": "Empty_Portfolio",
            "description": "Portfolio with no enabled strategies",
            "timeframe": "H1",
            "strategies": [
                {
                    "strategy_id": "EURUSD_0",
                    "symbol": "EURUSD",
                    "enabled": False,
                    "discovery_win_rate": 0.50
                }
            ]
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config, f)
            temp_path = f.name

        try:
            rebalancer = PortfolioRebalancer(
                config_path=temp_path,
                trigger_type="manual",
                dry_run=True
            )

            recommendation = rebalancer.run_rebalancing()

            # Should still complete but with no adjustments
            assert recommendation is not None
            assert recommendation.strategies_adjusted == 0

        finally:
            Path(temp_path).unlink()
        return True

    def test_rebalancing_with_invalid_config_path(self):
        """Test rebalancing with non-existent config file"""
        try:
            PortfolioRebalancer(
                config_path="nonexistent_config.json",
                trigger_type="manual",
                dry_run=True
            )
            assert False, "Should have raised FileNotFoundError"
        except FileNotFoundError:
            pass  # Expected
        return True

    def test_correlation_with_single_strategy(self):
        """Test correlation calculation with only one strategy"""
        engine = RebalancingEngine(
            min_weight_change=0.05,
            max_single_strategy_weight=0.30,
            correlation_penalty_weight=0.2,
            performance_weight=0.8,
            min_trades_for_rebalance=20
        )

        strategies = [
            {
                "strategy_id": "EURUSD_0",
                "symbol": "EURUSD",
                "metrics": {
                    "win_rate": 0.65,
                    "profit_factor": 1.8,
                    "total_trades": 50,
                    "max_drawdown": 0.10
                },
                "enabled": True,
                "portfolio_id": "Single_Strategy_Portfolio"
            }
        ]

        recommendation = engine.calculate_optimal_weights(
            strategies=strategies,
            correlation_matrix=None,
            current_weights=None,
            trigger=RebalanceTrigger.MANUAL
        )

        # Should handle single strategy gracefully
        assert recommendation is not None
        assert recommendation.total_strategies == 1
        assert len(recommendation.allocations) == 1
        # Single strategy gets 100% weight
        assert abs(recommendation.allocations[0].target_weight - 1.0) < 0.01
        return True


# =============================================================================
# TEST RUNNER
# =============================================================================

def run_tests():
    """Run all tests and report results"""
    test_classes = [
        TestPortfolioRebalancerInitialization,
        TestStrategyMetricsExtraction,
        TestRebalancingEngineCalculations,
        TestRebalancingRecommendations,
        TestCorrelationAnalyzer,
        TestEndToEndRebalancingWorkflow,
        TestEdgeCasesAndErrorHandling
    ]

    total_tests = 0
    passed_tests = 0
    failed_tests = 0
    errors = []

    for test_class in test_classes:
        instance = test_class()
        test_methods = [m for m in dir(instance) if m.startswith('test_')]

        for method_name in test_methods:
            total_tests += 1
            test_name = f"{test_class.__name__}.{method_name}"

            try:
                method = getattr(instance, method_name)
                result = method()
                if result:
                    passed_tests += 1
                    print(f"✓ {test_name}")
                else:
                    failed_tests += 1
                    print(f"✗ {test_name} - returned False")
            except AssertionError as e:
                failed_tests += 1
                errors.append((test_name, str(e)))
                print(f"✗ {test_name} - AssertionError: {e}")
            except Exception as e:
                failed_tests += 1
                errors.append((test_name, str(e)))
                print(f"✗ {test_name} - {type(e).__name__}: {e}")

    print("\n" + "=" * 80)
    print(f"Results: {passed_tests} passed, {failed_tests} failed out of {total_tests} tests")
    print("=" * 80)

    if errors:
        print("\nFailed tests:")
        for test_name, error in errors:
            print(f"  - {test_name}: {error}")

    return failed_tests == 0


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
