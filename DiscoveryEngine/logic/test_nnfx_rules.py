"""
Unit tests for NNFX Strategy Rules
Tests Alignment Filter and Bridge Too Far conformance
"""
import pytest
import numpy as np
import pandas as pd
from logic.nnfx_validation import NNFXValidator


@pytest.fixture
def validator():
    return NNFXValidator(min_samples=10)


class TestAlignmentFilter:
    """Tests for the alignment filter (replaces One-Candle Rule)"""

    def test_all_aligned(self, validator):
        """C1 signal with C2/Vol aligned -> entry at aligned candle"""
        c1_signals = np.array([0, 1, 0, 0, -1, 0])
        c2_aligned = np.array([False, True, False, True, True, False])
        vol_aligned = np.array([False, True, True, True, True, True])

        result = validator.apply_alignment_filter(c1_signals, c2_aligned, vol_aligned)

        assert result[1] == 1, "Should enter at index 1 (all aligned)"
        assert result[4] == -1, "Should enter at index 4 (all aligned)"

    def test_c1_present_no_c2_alignment(self, validator):
        """C1 signal present but C2 not aligned -> no entry"""
        c1_signals = np.array([0, 1, 1, 1, 0, 0])
        c2_aligned = np.array([False, False, False, True, True, True])
        vol_aligned = np.array([True, True, True, True, True, True])

        result = validator.apply_alignment_filter(c1_signals, c2_aligned, vol_aligned)

        assert result[1] == 0, "Should NOT enter at index 1 (C2 not aligned)"
        assert result[2] == 0, "Should NOT enter at index 2 (C2 not aligned)"
        assert result[3] == 1, "Should enter at index 3 (C1 and C2 aligned)"

    def test_persistent_alignment_generates_signals(self, validator):
        """Persistent alignment should generate signals (no flip requirement)"""
        # C1 stays bullish for multiple candles, C2 and Vol stay aligned
        c1_signals = np.array([0, 1, 1, 1, 1, 0])
        c2_aligned = np.array([False, True, True, True, True, False])
        vol_aligned = np.array([False, True, True, True, True, True])

        result = validator.apply_alignment_filter(c1_signals, c2_aligned, vol_aligned)

        # All candles where alignment exists should have signals
        assert result[1] == 1, "Should enter at index 1"
        assert result[2] == 1, "Should enter at index 2 (no flip required)"
        assert result[3] == 1, "Should enter at index 3 (no flip required)"
        assert result[4] == 1, "Should enter at index 4 (no flip required)"

    def test_c2_aligned_vol_not(self, validator):
        """C2 aligned but Volume not -> no entry"""
        c1_signals = np.array([0, 1, 0, 0, 0])
        c2_aligned = np.array([False, True, True, True, True])
        vol_aligned = np.array([False, False, False, False, False])

        result = validator.apply_alignment_filter(c1_signals, c2_aligned, vol_aligned)

        assert np.sum(result) == 0, "No entries should occur (volume never confirms)"


class TestBaselineCross:
    """Tests for baseline cross detection"""
    
    def test_bullish_cross(self, validator):
        """Price crossing above baseline -> bullish cross"""
        price = np.array([1.0, 0.9, 1.1, 1.2, 1.0])
        baseline = np.array([1.0, 1.0, 1.0, 1.0, 1.1])
        
        result = validator.detect_baseline_cross(price, baseline)
        
        assert result[2] == 1, "Should detect bullish cross at index 2"
        assert result[4] == -1, "Should detect bearish cross at index 4"
    
    def test_no_cross(self, validator):
        """Price stays above baseline -> no cross"""
        price = np.array([1.1, 1.2, 1.3, 1.4, 1.5])
        baseline = np.array([1.0, 1.0, 1.0, 1.0, 1.0])
        
        result = validator.detect_baseline_cross(price, baseline)
        
        assert np.sum(np.abs(result)) == 0, "No crosses should be detected"


class TestBridgeTooFar:
    """Tests for the Bridge Too Far rule implementation"""
    
    def test_stale_signal_skipped(self, validator):
        """C1 signaled 7+ candles before baseline cross -> skip trade"""
        # C1 has been bullish for 10 candles, baseline crosses at index 10
        signals = np.array([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0])  # Signal at baseline cross
        c1_buffer = np.array([1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0])  # Bullish for 10 candles
        baseline_cross = np.array([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0])  # Cross at index 10
        
        result = validator.apply_bridge_too_far(signals, c1_buffer, baseline_cross, threshold=7)
        
        assert result[10] == 0, "Signal should be filtered out (stale C1)"
    
    def test_fresh_signal_allowed(self, validator):
        """C1 signaled <7 candles before baseline cross -> allow trade"""
        # C1 went bullish 5 candles ago, baseline crosses at index 10
        signals = np.array([0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0])
        c1_buffer = np.array([-1, -1, -1, -1, -1, 1, 1, 1, 1, 1, 1, 0])  # Bullish from index 5
        baseline_cross = np.array([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0])
        
        result = validator.apply_bridge_too_far(signals, c1_buffer, baseline_cross, threshold=7)
        
        assert result[10] == 1, "Signal should be allowed (C1 fresh)"
    
    def test_exactly_at_threshold(self, validator):
        """C1 signaled exactly 7 candles -> skip (at threshold)"""
        # C1 bullish for exactly 7 candles before cross
        signals = np.zeros(12, dtype=int)
        signals[10] = 1
        c1_buffer = np.array([-1, -1, -1, 1, 1, 1, 1, 1, 1, 1, 1, 0])  # Bullish from index 3
        baseline_cross = np.zeros(12, dtype=int)
        baseline_cross[10] = 1
        
        result = validator.apply_bridge_too_far(signals, c1_buffer, baseline_cross, threshold=7)
        
        assert result[10] == 0, "Signal at exact threshold should be skipped"
    
    def test_no_baseline_cross(self, validator):
        """No baseline cross -> rule doesn't apply"""
        signals = np.array([0, 0, 1, 0, 0, 0, 0, 0, 1, 0])
        c1_buffer = np.array([1, 1, 1, 1, 1, 1, 1, 1, 1, 1])
        baseline_cross = np.zeros(10, dtype=int)  # No crosses
        
        result = validator.apply_bridge_too_far(signals, c1_buffer, baseline_cross, threshold=7)
        
        # Signals should remain since bridge-too-far only applies at baseline crosses
        assert np.array_equal(result, signals), "Signals unchanged when no baseline cross"
