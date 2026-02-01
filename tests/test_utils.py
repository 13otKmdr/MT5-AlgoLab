"""
Unit tests for DiscoveryEngine/utils modules

Tests:
- atomic_write_json from atomic_file.py
- timeframe scaling functions from timeframe_scaling.py
"""
import pytest
import json
import os
import tempfile
import shutil
from pathlib import Path
import pandas as pd

from DiscoveryEngine.utils.atomic_file import atomic_write_json
from DiscoveryEngine.utils.timeframe_scaling import (
    get_scaling_factor,
    scale_period_value,
    scale_param_range,
    scale_indicator_config,
    scale_config_for_timeframe,
    create_scaled_config_from_base,
    apply_timeframe_scaling,
    TIMEFRAME_MINUTES,
    BASE_TIMEFRAME
)


class TestAtomicWriteJson:
    """Tests for atomic_write_json function"""

    def test_writes_simple_dict(self):
        """Test writing a simple dictionary"""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = Path(tmpdir) / "test.json"
            data = {"key": "value", "number": 42}

            atomic_write_json(filepath, data)

            assert filepath.exists()
            with open(filepath, 'r') as f:
                result = json.load(f)
            assert result == data

    def test_creates_parent_directories(self):
        """Test that parent directories are created if they don't exist"""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = Path(tmpdir) / "subdir" / "nested" / "test.json"
            data = {"test": "data"}

            atomic_write_json(filepath, data)

            assert filepath.exists()
            with open(filepath, 'r') as f:
                result = json.load(f)
            assert result == data

    def test_overwrites_existing_file(self):
        """Test overwriting an existing file"""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = Path(tmpdir) / "test.json"
            old_data = {"old": "data"}
            new_data = {"new": "data"}

            atomic_write_json(filepath, old_data)
            atomic_write_json(filepath, new_data)

            with open(filepath, 'r') as f:
                result = json.load(f)
            assert result == new_data

    def test_preserves_json_formatting(self):
        """Test that JSON formatting is preserved with kwargs"""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = Path(tmpdir) / "test.json"
            data = {"key": "value", "nested": {"a": 1, "b": 2}}

            atomic_write_json(filepath, data, indent=2)

            with open(filepath, 'r') as f:
                content = f.read()
            assert '\n' in content  # Formatted with newlines

    def test_handles_pathlib_path(self):
        """Test that pathlib.Path objects are handled"""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = Path(tmpdir) / "test.json"
            data = {"test": "data"}

            atomic_write_json(filepath, data)

            assert filepath.exists()


class TestGetScalingFactor:
    """Tests for get_scaling_factor function"""

    def test_h1_to_h1_factor_is_one(self):
        """Test scaling factor for same timeframe is 1.0"""
        factor = get_scaling_factor('H1', 'H1')
        assert factor == 1.0

    def test_h1_to_h4_factor_greater_than_one(self):
        """Test scaling factor from H1 to H4 is > 1.0"""
        factor = get_scaling_factor('H4', 'H1')
        assert factor > 1.0
        # H4 is 4x H1, sqrt(4) = 2.0
        assert abs(factor - 2.0) < 0.01

    def test_h1_to_d1_factor(self):
        """Test scaling factor from H1 to D1"""
        factor = get_scaling_factor('D1', 'H1')
        # D1 is 24x H1, sqrt(24) ≈ 4.9
        assert factor > 4.0
        assert factor < 5.0

    def test_unknown_timeframe_returns_one(self):
        """Test unknown timeframe returns 1.0"""
        factor = get_scaling_factor('INVALID', 'H1')
        assert factor == 1.0

    def test_m1_to_h1_factor(self):
        """Test scaling factor from M1 to H1 (inverse direction)"""
        factor = get_scaling_factor('H1', 'M1')
        # H1 is 60x M1, sqrt(60) ≈ 7.75
        assert factor > 7.0
        assert factor < 8.0


class TestScalePeriodValue:
    """Tests for scale_period_value function"""

    def test_scales_integer_value(self):
        """Test scaling an integer period value"""
        result = scale_period_value(14, 2.0)
        assert result == 28  # 14 * 2.0

    def test_rounds_to_nearest_integer(self):
        """Test rounding of scaled value"""
        result = scale_period_value(10, 1.55)
        assert result == 16  # 10 * 1.55 = 15.5, rounds to 16

    def test_enforces_minimum_value(self):
        """Test that minimum value constraint is enforced"""
        result = scale_period_value(1, 0.5, min_val=2)
        assert result == 2  # Would be 0.5, but min is 2

    def test_default_min_value_is_two(self):
        """Test default minimum value is 2"""
        result = scale_period_value(1, 0.1)
        assert result == 2  # Default min_val=2


class TestScaleParamRange:
    """Tests for scale_param_range function"""

    def test_scales_three_element_range(self):
        """Test scaling [min, max, step] range"""
        result = scale_param_range([10, 20, 2], 2.0)
        assert result == [20, 40, 4]

    def test_handles_rounding(self):
        """Test rounding in range scaling"""
        result = scale_param_range([10, 15, 1], 1.55)
        # min: 10*1.55=15.5->16, max: 15*1.55=23.25->23, step: 1*1.55=1.55->2
        assert result[0] == 16
        assert result[1] == 23
        assert result[2] == 2

    def test_ensures_max_greater_than_min(self):
        """Test that max is adjusted if not greater than min"""
        result = scale_param_range([10, 11, 5], 0.1)
        # min: 1, max: 1 (after rounding), step: 1
        # max should be adjusted to min + step
        assert result[1] > result[0]

    def test_returns_invalid_range_as_is(self):
        """Test that invalid ranges are returned unchanged"""
        result = scale_param_range([10, 20], 2.0)  # Only 2 elements
        assert result == [10, 20]

    def test_returns_non_list_as_is(self):
        """Test that non-list values are returned unchanged"""
        result = scale_param_range("not_a_list", 2.0)
        assert result == "not_a_list"


class TestScaleIndicatorConfig:
    """Tests for scale_indicator_config function"""

    def test_scales_period_ranges(self):
        """Test scaling param_ranges in indicator config"""
        config = {
            'name': 'EMA',
            'param_ranges': {
                'period': [10, 20, 2]
            }
        }
        result = scale_indicator_config(config, 2.0)

        assert result['param_ranges']['period'] == [20, 40, 4]

    def test_skips_non_scalable_params(self):
        """Test that non-scalable params are skipped"""
        config = {
            'name': 'RSI',
            'param_ranges': {
                'period': [10, 20, 2],
                'threshold': [30, 70, 5]  # Should be skipped
            }
        }
        result = scale_indicator_config(config, 2.0)

        assert result['param_ranges']['period'] == [20, 40, 4]
        assert result['param_ranges']['threshold'] == [30, 70, 5]  # Unchanged

    def test_skips_non_list_param_ranges(self):
        """Test that non-list param_ranges are skipped"""
        config = {
            'name': 'Test',
            'param_ranges': {
                'period': [10, 20, 2],
                'fixed_value': 14  # Not a list, should be skipped
            }
        }
        result = scale_indicator_config(config, 2.0)

        assert result['param_ranges']['period'] == [20, 40, 4]
        assert result['param_ranges']['fixed_value'] == 14

    def test_creates_copy_does_not_modify_original(self):
        """Test that original config is not modified"""
        config = {
            'name': 'EMA',
            'param_ranges': {
                'period': [10, 20, 2]
            }
        }
        original_period = config['param_ranges']['period'][0]

        scale_indicator_config(config, 2.0)

        assert config['param_ranges']['period'][0] == original_period


class TestScaleConfigForTimeframe:
    """Tests for scale_config_for_timeframe function"""

    def test_scales_indicators_section(self):
        """Test scaling indicators section"""
        config = {
            'symbol_settings': {'timeframe': 'H4'},
            'indicators': [
                {'name': 'EMA', 'param_ranges': {'period': [10, 20, 2]}}
            ]
        }
        result = scale_config_for_timeframe(config, 'H4')

        # H4 scaling factor is sqrt(4) = 2.0
        assert result['indicators'][0]['param_ranges']['period'] == [20, 40, 4]

    def test_updates_forward_bars(self):
        """Test that forward_bars is updated for timeframe"""
        config = {
            'symbol_settings': {
                'timeframe': 'H4',
                'forward_bars': 14
            }
        }
        result = scale_config_for_timeframe(config, 'H4')

        assert result['symbol_settings']['forward_bars'] == 5  # H4 value

    def test_updates_data_count(self):
        """Test that data_count is updated for timeframe"""
        config = {
            'symbol_settings': {
                'timeframe': 'D1',
                'data_count': 5000
            }
        }
        result = scale_config_for_timeframe(config, 'D1')

        assert result['symbol_settings']['data_count'] == 2500  # D1 value

    def test_scales_confirmations(self):
        """Test scaling confirmations section"""
        config = {
            'symbol_settings': {'timeframe': 'H4'},
            'confirmations': [
                {'name': 'RSI', 'param_ranges': {'period': [10, 20, 2]}}
            ]
        }
        result = scale_config_for_timeframe(config, 'H4')

        assert result['confirmations'][0]['param_ranges']['period'] == [20, 40, 4]

    def test_disables_top_n_for_longer_timeframes(self):
        """Test that top_n_per_symbol is disabled for H4+"""
        config = {
            'symbol_settings': {'timeframe': 'H4'},
            'top_n_per_symbol': 10
        }
        result = scale_config_for_timeframe(config, 'H4')

        assert result['top_n_per_symbol'] == 0

    def test_no_scaling_for_h1(self):
        """Test that H1 timeframe returns config unchanged"""
        config = {
            'symbol_settings': {'timeframe': 'H1'},
            'indicators': [
                {'name': 'EMA', 'param_ranges': {'period': [10, 20, 2]}}
            ]
        }
        result = scale_config_for_timeframe(config, 'H1')

        assert result['indicators'][0]['param_ranges']['period'] == [10, 20, 2]

    def test_detects_timeframe_from_config(self):
        """Test detecting timeframe from config when not provided"""
        config = {
            'symbol_settings': {'timeframe': 'H4'},
            'indicators': [
                {'name': 'EMA', 'param_ranges': {'period': [10, 20, 2]}}
            ]
        }
        result = scale_config_for_timeframe(config)  # No timeframe arg

        assert result['indicators'][0]['param_ranges']['period'] == [20, 40, 4]


class TestCreateScaledConfigFromBase:
    """Tests for create_scaled_config_from_base function"""

    def test_updates_timeframe_in_settings(self):
        """Test that timeframe is updated in settings"""
        base_config = {
            'symbol_settings': {'timeframe': 'H1'},
            'output_file': 'results_H1.json'
        }
        result = create_scaled_config_from_base(base_config, 'H4')

        assert result['symbol_settings']['timeframe'] == 'H4'

    def test_updates_output_filename(self):
        """Test that output_file filename is updated"""
        base_config = {
            'symbol_settings': {'timeframe': 'H1'},
            'output_file': 'discovery_results_H1.json'
        }
        result = create_scaled_config_from_base(base_config, 'H4')

        assert 'H4' in result['output_file']
        assert 'H1' not in result['output_file']

    def test_scales_parameters(self):
        """Test that parameters are scaled"""
        base_config = {
            'symbol_settings': {'timeframe': 'H1'},
            'indicators': [
                {'name': 'EMA', 'param_ranges': {'period': [10, 20, 2]}}
            ]
        }
        result = create_scaled_config_from_base(base_config, 'H4')

        assert result['indicators'][0]['param_ranges']['period'] == [20, 40, 4]

    def test_handles_missing_h1_in_filename(self):
        """Test handling when H1 not in filename"""
        base_config = {
            'symbol_settings': {'timeframe': 'H1'},
            'output_file': 'results.json'
        }
        result = create_scaled_config_from_base(base_config, 'H4')

        assert 'H4' in result['output_file']


class TestApplyTimeframeScaling:
    """Tests for apply_timeframe_scaling convenience function"""

    def test_calls_scale_config_for_timeframe(self):
        """Test that it delegates to scale_config_for_timeframe"""
        config = {
            'symbol_settings': {'timeframe': 'H4'},
            'indicators': [
                {'name': 'EMA', 'param_ranges': {'period': [10, 20, 2]}}
            ]
        }
        result = apply_timeframe_scaling(config)

        # Should be scaled
        assert result['indicators'][0]['param_ranges']['period'] == [20, 40, 4]


class TestTimeframeConstants:
    """Tests for timeframe scaling constants"""

    def test_timeframe_minutes_definitions(self):
        """Test that TIMEFRAME_MINUTES has correct values"""
        assert TIMEFRAME_MINUTES['M1'] == 1
        assert TIMEFRAME_MINUTES['M5'] == 5
        assert TIMEFRAME_MINUTES['H1'] == 60
        assert TIMEFRAME_MINUTES['H4'] == 240
        assert TIMEFRAME_MINUTES['D1'] == 1440

    def test_base_timeframe_is_h1(self):
        """Test that BASE_TIMEFRAME is H1"""
        assert BASE_TIMEFRAME == 'H1'
