import unittest
from StrategyFactory.risk.correlation_analyzer import CorrelationAnalyzer

class TestCorrelationAnalyzer(unittest.TestCase):
    def setUp(self):
        """Set up test fixtures"""
        self.ca = CorrelationAnalyzer()

    def test_initialization(self):
        """Test that CorrelationAnalyzer initializes correctly"""
        self.assertIsInstance(self.ca.correlation_cache, dict)
        self.assertEqual(len(self.ca.correlation_cache), 0)

    def test_pearson_correlation_perfect_positive(self):
        """Test Pearson correlation with perfect positive correlation"""
        x = [1.0, 2.0, 3.0, 4.0, 5.0]
        y = [2.0, 4.0, 6.0, 8.0, 10.0]  # y = 2x
        corr = self.ca._pearson_correlation(x, y)
        self.assertIsNotNone(corr)
        self.assertAlmostEqual(corr, 1.0, places=3)

    def test_pearson_correlation_perfect_negative(self):
        """Test Pearson correlation with perfect negative correlation"""
        x = [1.0, 2.0, 3.0, 4.0, 5.0]
        y = [5.0, 4.0, 3.0, 2.0, 1.0]  # y = -x + 6
        corr = self.ca._pearson_correlation(x, y)
        self.assertIsNotNone(corr)
        self.assertAlmostEqual(corr, -1.0, places=3)

    def test_pearson_correlation_zero(self):
        """Test Pearson correlation with no correlation"""
        x = [1.0, 2.0, 3.0, 4.0, 5.0]
        y = [3.0, 1.0, 4.0, 2.0, 5.0]  # No clear relationship
        corr = self.ca._pearson_correlation(x, y)
        self.assertIsNotNone(corr)
        self.assertLessEqual(abs(corr), 0.5)  # Should be low correlation

    def test_pearson_correlation_zero_variance(self):
        """Test Pearson correlation with zero variance (constant values)"""
        x = [1.0, 1.0, 1.0, 1.0]
        y = [2.0, 4.0, 6.0, 8.0]
        corr = self.ca._pearson_correlation(x, y)
        self.assertEqual(corr, 0.0)  # Should return 0.0 for zero variance

    def test_pearson_correlation_length_mismatch(self):
        """Test Pearson correlation with different length series"""
        x = [1.0, 2.0, 3.0]
        y = [1.0, 2.0]  # Different length
        corr = self.ca._pearson_correlation(x, y)
        self.assertIsNone(corr)  # Should return None for mismatched lengths

    def test_pearson_correlation_insufficient_data(self):
        """Test Pearson correlation with less than 2 data points"""
        x = [1.0]
        y = [2.0]
        corr = self.ca._pearson_correlation(x, y)
        self.assertIsNone(corr)  # Should return None for insufficient data

    def test_spearman_correlation_perfect_positive(self):
        """Test Spearman correlation with perfect positive rank correlation"""
        x = [1.0, 2.0, 3.0, 4.0, 5.0]
        y = [10.0, 20.0, 30.0, 40.0, 50.0]
        corr = self.ca._spearman_correlation(x, y)
        self.assertIsNotNone(corr)
        self.assertAlmostEqual(corr, 1.0, places=3)

    def test_spearman_correlation_with_ties(self):
        """Test Spearman correlation handles tied values correctly"""
        x = [1.0, 2.0, 2.0, 3.0, 4.0]  # Has ties
        y = [5.0, 4.0, 4.0, 3.0, 2.0]
        corr = self.ca._spearman_correlation(x, y)
        self.assertIsNotNone(corr)
        self.assertLess(corr, 0)  # Should be negative correlation

    def test_calculate_correlation_matrix_basic(self):
        """Test basic correlation matrix calculation"""
        strategy_data = {
            1: [
                {"date": "2024-01-01", "total_pnl": 100.0},
                {"date": "2024-01-02", "total_pnl": 200.0},
                {"date": "2024-01-03", "total_pnl": 300.0},
            ],
            2: [
                {"date": "2024-01-01", "total_pnl": 150.0},
                {"date": "2024-01-02", "total_pnl": 250.0},
                {"date": "2024-01-03", "total_pnl": 350.0},
            ],
        }
        matrix = self.ca.calculate_correlation_matrix(strategy_data, method="pearson")
        self.assertIsInstance(matrix, dict)
        self.assertGreater(len(matrix), 0)  # Should have some correlations
        # Check self-correlation exists
        self.assertIn((1, 1), matrix)
        self.assertIn((2, 2), matrix)
        self.assertAlmostEqual(matrix[(1, 1)], 1.0, places=3)
        self.assertAlmostEqual(matrix[(2, 2)], 1.0, places=3)

    def test_calculate_correlation_matrix_empty_data(self):
        """Test correlation matrix with empty data"""
        matrix = self.ca.calculate_correlation_matrix({})
        self.assertEqual(matrix, {})  # Should return empty dict

    def test_calculate_correlation_matrix_invalid_method(self):
        """Test correlation matrix with invalid method (should default to pearson)"""
        strategy_data = {
            1: [{"date": "2024-01-01", "total_pnl": 100.0}],
            2: [{"date": "2024-01-01", "total_pnl": 150.0}],
        }
        matrix = self.ca.calculate_correlation_matrix(strategy_data, method="invalid")
        self.assertIsInstance(matrix, dict)  # Should still work with default

    def test_calculate_correlation_matrix_different_metrics(self):
        """Test correlation matrix with different metrics"""
        strategy_data = {
            1: [
                {"date": "2024-01-01", "total_pnl": 100.0, "win_rate": 0.6},
                {"date": "2024-01-02", "total_pnl": 200.0, "win_rate": 0.7},
            ],
            2: [
                {"date": "2024-01-01", "total_pnl": 150.0, "win_rate": 0.5},
                {"date": "2024-01-02", "total_pnl": 250.0, "win_rate": 0.8},
            ],
        }
        matrix = self.ca.calculate_correlation_matrix(strategy_data, metric="win_rate")
        self.assertIsInstance(matrix, dict)
        self.assertGreater(len(matrix), 0)

    def test_align_time_series(self):
        """Test time series alignment"""
        strategy_data = {
            1: [
                {"date": "2024-01-01", "total_pnl": 100.0},
                {"date": "2024-01-02", "total_pnl": 200.0},
                {"date": "2024-01-03", "total_pnl": 300.0},
            ],
            2: [
                {"date": "2024-01-01", "total_pnl": 150.0},
                {"date": "2024-01-03", "total_pnl": 350.0},  # Missing 2024-01-02
            ],
            3: [
                {"date": "2024-01-01", "total_pnl": 120.0},
                {"date": "2024-01-02", "total_pnl": 220.0},
                {"date": "2024-01-03", "total_pnl": 320.0},
            ],
        }
        aligned = self.ca._align_time_series(strategy_data, "total_pnl")
        # Should only include common date (2024-01-01 and 2024-01-03 are in all)
        # Actually 2024-01-02 is missing in strategy 2, so only 2024-01-01 and 2024-01-03
        self.assertIsInstance(aligned, dict)
        self.assertEqual(len(aligned), 3)  # All 3 strategies
        # Each should have same length (only common dates)
        lengths = [len(series) for series in aligned.values()]
        self.assertTrue(all(l == lengths[0] for l in lengths))

    def test_align_time_series_empty_data(self):
        """Test time series alignment with empty data"""
        aligned = self.ca._align_time_series({}, "total_pnl")
        self.assertEqual(aligned, {})  # Should return empty dict

    def test_align_time_series_no_common_dates(self):
        """Test time series alignment with no common dates"""
        strategy_data = {
            1: [{"date": "2024-01-01", "total_pnl": 100.0}],
            2: [{"date": "2024-01-02", "total_pnl": 200.0}],  # Different date
        }
        aligned = self.ca._align_time_series(strategy_data, "total_pnl")
        self.assertEqual(aligned, {})  # Should return empty dict

    def test_get_high_correlation_pairs(self):
        """Test filtering high correlation pairs"""
        matrix = {
            (1, 2): 0.8,
            (1, 3): 0.5,
            (2, 3): -0.9,
            (1, 1): 1.0,  # Self-correlation
            (2, 2): 1.0,
        }
        high_pairs = self.ca.get_high_correlation_pairs(matrix, threshold=0.7)
        # Should include (1,2) with 0.8 and (2,3) with -0.9 (abs > 0.7)
        # Should exclude self-correlations
        self.assertGreater(len(high_pairs), 0)
        # Check that self-correlations are excluded
        for strat_a, strat_b, corr in high_pairs:
            self.assertNotEqual(strat_a, strat_b)
        # Should be sorted by absolute correlation descending
        if len(high_pairs) > 1:
            self.assertGreaterEqual(abs(high_pairs[0][2]), abs(high_pairs[1][2]))

    def test_get_high_correlation_pairs_empty_matrix(self):
        """Test getting high correlation pairs from empty matrix"""
        high_pairs = self.ca.get_high_correlation_pairs({}, threshold=0.7)
        self.assertEqual(high_pairs, [])  # Should return empty list

    def test_calculate_portfolio_correlation_risk(self):
        """Test portfolio correlation risk calculation"""
        matrix = {
            (1, 2): 0.6,
            (1, 3): 0.8,
            (2, 3): 0.4,
        }
        weights = {1: 0.5, 2: 0.3, 3: 0.2}
        risk = self.ca.calculate_portfolio_correlation_risk(matrix, weights)

        self.assertIsInstance(risk, dict)
        self.assertIn("average_correlation", risk)
        self.assertIn("max_correlation", risk)
        self.assertIn("min_correlation", risk)
        self.assertIn("highly_correlated_count", risk)
        self.assertIn("concentration_risk", risk)
        self.assertIn(risk["concentration_risk"], ["Low", "Medium", "High"])

    def test_calculate_portfolio_correlation_risk_empty_data(self):
        """Test portfolio risk with empty data"""
        risk = self.ca.calculate_portfolio_correlation_risk({}, {})
        self.assertEqual(risk, {})  # Should return empty dict

    def test_calculate_portfolio_correlation_risk_high_concentration(self):
        """Test portfolio risk detects high concentration"""
        matrix = {
            (1, 2): 0.9,
            (1, 3): 0.8,
            (2, 3): 0.85,
        }
        weights = {1: 0.33, 2: 0.33, 3: 0.34}
        risk = self.ca.calculate_portfolio_correlation_risk(matrix, weights)
        self.assertEqual(risk["concentration_risk"], "High")

    def test_calculate_portfolio_correlation_risk_low_concentration(self):
        """Test portfolio risk detects low concentration"""
        matrix = {
            (1, 2): 0.2,
            (1, 3): 0.3,
            (2, 3): 0.1,
        }
        weights = {1: 0.33, 2: 0.33, 3: 0.34}
        risk = self.ca.calculate_portfolio_correlation_risk(matrix, weights)
        self.assertEqual(risk["concentration_risk"], "Low")

    def test_format_correlation_matrix(self):
        """Test formatting correlation matrix as string"""
        matrix = {
            (1, 1): 1.0,
            (1, 2): 0.8,
            (2, 1): 0.8,
            (2, 2): 1.0,
        }
        formatted = self.ca.format_correlation_matrix(matrix)
        self.assertIsInstance(formatted, str)
        self.assertIn("S1", formatted)  # Should contain strategy labels
        self.assertIn("S2", formatted)
        self.assertIn("1.000", formatted)  # Should contain diagonal values

    def test_format_correlation_matrix_with_names(self):
        """Test formatting correlation matrix with custom names"""
        matrix = {
            (1, 1): 1.0,
            (1, 2): 0.8,
            (2, 1): 0.8,
            (2, 2): 1.0,
        }
        names = {1: "Strategy A", 2: "Strategy B"}
        formatted = self.ca.format_correlation_matrix(matrix, names)
        self.assertIsInstance(formatted, str)
        self.assertIn("Strategy A", formatted)
        self.assertIn("Strategy B", formatted)

    def test_format_correlation_matrix_empty(self):
        """Test formatting empty correlation matrix"""
        formatted = self.ca.format_correlation_matrix({})
        self.assertEqual(formatted, "No correlation data available")

    def test_clear_cache(self):
        """Test clearing the correlation cache"""
        # Add something to cache
        self.ca.correlation_cache["test"] = {"data": "value"}
        self.assertEqual(len(self.ca.correlation_cache), 1)

        # Clear cache
        self.ca.clear_cache()
        self.assertEqual(len(self.ca.correlation_cache), 0)

    def test_spearman_with_snapshot_date(self):
        """Test alignment with snapshot_date field instead of date"""
        strategy_data = {
            1: [
                {"snapshot_date": "2024-01-01", "total_pnl": 100.0},
                {"snapshot_date": "2024-01-02", "total_pnl": 200.0},
            ],
            2: [
                {"snapshot_date": "2024-01-01", "total_pnl": 150.0},
                {"snapshot_date": "2024-01-02", "total_pnl": 250.0},
            ],
        }
        matrix = self.ca.calculate_correlation_matrix(strategy_data, metric="total_pnl")
        self.assertIsInstance(matrix, dict)
        self.assertGreater(len(matrix), 0)

    def test_correlation_clamping(self):
        """Test that correlation values are properly clamped to [-1, 1]"""
        # Create series that might have floating point issues
        x = [1.0, 2.0, 3.0, 4.0, 5.0]
        y = [1.0, 2.0, 3.0, 4.0, 5.0]  # Perfect correlation
        corr = self.ca._pearson_correlation(x, y)
        self.assertIsNotNone(corr)
        self.assertGreaterEqual(corr, -1.0)
        self.assertLessEqual(corr, 1.0)


if __name__ == "__main__":
    unittest.main()
