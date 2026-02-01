"""
Simple test runner for test_param_generation.py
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

from DiscoveryEngine.main_trigger_analyzer import TriggerAnalyzer
from DiscoveryEngine.main_confirmation_analyzer import ConfirmationAnalyzer
from DiscoveryEngine.main_baseline_analyzer import BaselineAnalyzer
from DiscoveryEngine.main_volume_analyzer import VolumeAnalyzer
from StrategyFactory.utils.param_generator import generate_param_combinations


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
        return False


# Test functions
def test_trigger_empty_ranges():
    analyzer = TriggerAnalyzer.__new__(TriggerAnalyzer)
    result = analyzer._generate_param_sets({})
    assert result == [{}], f"Expected [{{}}], got {result}"


def test_trigger_single_parameter():
    analyzer = TriggerAnalyzer.__new__(TriggerAnalyzer)
    param_ranges = {'period': [5, 15, 5]}
    result = analyzer._generate_param_sets(param_ranges)
    expected = [{'period': 5}, {'period': 10}, {'period': 15}]
    assert result == expected, f"Expected {expected}, got {result}"


def test_trigger_multiple_parameters():
    analyzer = TriggerAnalyzer.__new__(TriggerAnalyzer)
    param_ranges = {'period': [5, 10, 5], 'smooth': [2, 4, 2]}
    result = analyzer._generate_param_sets(param_ranges)
    assert len(result) == 4, f"Expected 4 combinations, got {len(result)}"


def test_confirmation_empty_ranges():
    analyzer = ConfirmationAnalyzer.__new__(ConfirmationAnalyzer)
    result = analyzer._generate_param_sets({})
    assert result == [{}]


def test_confirmation_single_parameter():
    analyzer = ConfirmationAnalyzer.__new__(ConfirmationAnalyzer)
    param_ranges = {'period': [10, 20, 10]}
    result = analyzer._generate_param_sets(param_ranges)
    expected = [{'period': 10}, {'period': 20}]
    assert result == expected


def test_baseline_empty_ranges():
    analyzer = BaselineAnalyzer.__new__(BaselineAnalyzer)
    result = analyzer._generate_params({})
    assert result == [{}]


def test_baseline_single_parameter():
    analyzer = BaselineAnalyzer.__new__(BaselineAnalyzer)
    ranges = {'period': [10, 30, 10]}
    result = analyzer._generate_params(ranges)
    expected = [{'period': 10}, {'period': 20}, {'period': 30}]
    assert result == expected


def test_volume_empty_ranges():
    analyzer = VolumeAnalyzer.__new__(VolumeAnalyzer)
    result = analyzer._generate_params({})
    assert result == [{}]


def test_volume_single_parameter():
    analyzer = VolumeAnalyzer.__new__(VolumeAnalyzer)
    ranges = {'period': [5, 15, 5]}
    result = analyzer._generate_params(ranges)
    expected = [{'period': 5}, {'period': 10}, {'period': 15}]
    assert result == expected


def test_strategy_factory_empty_config():
    config = {'name': 'TestIndicator'}
    result = generate_param_combinations(config)
    assert result == [{}]


def test_strategy_factory_defaults_only():
    config = {'name': 'TRIX', 'params': {'period': 7}}
    result = generate_param_combinations(config)
    assert result == [{'period': 7}]


def test_strategy_factory_range_format():
    config = {
        'name': 'TRIX',
        'params': {'period': 7},
        'param_ranges': {'period': [5, 15, 5]}
    }
    result = generate_param_combinations(config)
    expected = [{'period': 5}, {'period': 10}, {'period': 15}]
    assert result == expected


def test_consistency_across_analyzers():
    param_ranges = {'period': [10, 20, 5], 'smooth': [1, 2, 1]}

    trigger = TriggerAnalyzer.__new__(TriggerAnalyzer)
    confirmation = ConfirmationAnalyzer.__new__(ConfirmationAnalyzer)
    baseline = BaselineAnalyzer.__new__(BaselineAnalyzer)
    volume = VolumeAnalyzer.__new__(VolumeAnalyzer)

    trigger_result = trigger._generate_param_sets(param_ranges)
    confirmation_result = confirmation._generate_param_sets(param_ranges)
    baseline_result = baseline._generate_params(param_ranges)
    volume_result = volume._generate_params(param_ranges)

    assert trigger_result == confirmation_result, "Trigger and Confirmation mismatch"
    assert trigger_result == baseline_result, "Trigger and Baseline mismatch"
    assert trigger_result == volume_result, "Trigger and Volume mismatch"
    assert len(trigger_result) == 6, f"Expected 6 combinations, got {len(trigger_result)}"


def test_large_combination_count():
    analyzer = TriggerAnalyzer.__new__(TriggerAnalyzer)
    param_ranges = {
        'period': [5, 20, 1],   # 16 values
        'smooth': [1, 5, 1]     # 5 values
    }
    result = analyzer._generate_param_sets(param_ranges)
    assert len(result) == 80, f"Expected 80 combinations, got {len(result)}"

    # Verify uniqueness
    result_tuples = [tuple(sorted(d.items())) for d in result]
    assert len(set(result_tuples)) == 80, "All combinations should be unique"


# NEW: Direct value list tests
def test_trigger_direct_list_two_elements():
    """Two-element list should be treated as direct values"""
    analyzer = TriggerAnalyzer.__new__(TriggerAnalyzer)
    param_ranges = {'period': [3, 5]}
    result = analyzer._generate_param_sets(param_ranges)
    expected = [{'period': 3}, {'period': 5}]
    assert result == expected, f"Expected {expected}, got {result}"


def test_trigger_direct_list_three_elements():
    """Three-element list [9, 14, 21] should be treated as direct values"""
    analyzer = TriggerAnalyzer.__new__(TriggerAnalyzer)
    param_ranges = {'period': [9, 14, 21]}
    result = analyzer._generate_param_sets(param_ranges)
    expected = [{'period': 9}, {'period': 14}, {'period': 21}]
    assert result == expected, f"Expected {expected}, got {result}"


def test_trigger_multi_param_direct_lists():
    """Multiple parameters with direct value lists"""
    analyzer = TriggerAnalyzer.__new__(TriggerAnalyzer)
    param_ranges = {
        'k_period': [10, 14, 18],
        'd_period': [3, 5],
        'slowing': [2, 3]
    }
    result = analyzer._generate_param_sets(param_ranges)
    assert len(result) == 12, f"Expected 12 combinations, got {len(result)}"
    assert {'k_period': 10, 'd_period': 3, 'slowing': 2} in result
    assert {'k_period': 18, 'd_period': 5, 'slowing': 3} in result


def test_confirmation_direct_list_two_elements():
    """Confirmation analyzer: Two-element direct list"""
    analyzer = ConfirmationAnalyzer.__new__(ConfirmationAnalyzer)
    param_ranges = {'d_period': [3, 5]}
    result = analyzer._generate_param_sets(param_ranges)
    expected = [{'d_period': 3}, {'d_period': 5}]
    assert result == expected, f"Expected {expected}, got {result}"


def test_baseline_direct_list_three_elements():
    """Baseline analyzer: Three-element direct list"""
    analyzer = BaselineAnalyzer.__new__(BaselineAnalyzer)
    ranges = {'period': [9, 14, 21]}
    result = analyzer._generate_params(ranges)
    expected = [{'period': 9}, {'period': 14}, {'period': 21}]
    assert result == expected, f"Expected {expected}, got {result}"


def test_volume_direct_list_multi_param():
    """Volume analyzer: Multi-param with direct lists"""
    analyzer = VolumeAnalyzer.__new__(VolumeAnalyzer)
    ranges = {
        'k_period': [10, 14, 18],
        'd_period': [3, 5],
        'slowing': [2, 3]
    }
    result = analyzer._generate_params(ranges)
    assert len(result) == 12, f"Expected 12 combinations, got {len(result)}"
    assert {'k_period': 10, 'd_period': 3, 'slowing': 2} in result


def main():
    """Run all tests and report results"""
    print("=" * 60)
    print("Parameter Generation Tests")
    print("=" * 60)

    tests = [
        ("TriggerAnalyzer: Empty ranges", test_trigger_empty_ranges),
        ("TriggerAnalyzer: Single parameter", test_trigger_single_parameter),
        ("TriggerAnalyzer: Multiple parameters", test_trigger_multiple_parameters),
        ("TriggerAnalyzer: Direct list (2 elements)", test_trigger_direct_list_two_elements),
        ("TriggerAnalyzer: Direct list (3 elements)", test_trigger_direct_list_three_elements),
        ("TriggerAnalyzer: Multi-param direct lists", test_trigger_multi_param_direct_lists),
        ("ConfirmationAnalyzer: Empty ranges", test_confirmation_empty_ranges),
        ("ConfirmationAnalyzer: Single parameter", test_confirmation_single_parameter),
        ("ConfirmationAnalyzer: Direct list (2 elements)", test_confirmation_direct_list_two_elements),
        ("BaselineAnalyzer: Empty ranges", test_baseline_empty_ranges),
        ("BaselineAnalyzer: Single parameter", test_baseline_single_parameter),
        ("BaselineAnalyzer: Direct list (3 elements)", test_baseline_direct_list_three_elements),
        ("VolumeAnalyzer: Empty ranges", test_volume_empty_ranges),
        ("VolumeAnalyzer: Single parameter", test_volume_single_parameter),
        ("VolumeAnalyzer: Multi-param direct lists", test_volume_direct_list_multi_param),
        ("StrategyFactory: Empty config", test_strategy_factory_empty_config),
        ("StrategyFactory: Defaults only", test_strategy_factory_defaults_only),
        ("StrategyFactory: Range format", test_strategy_factory_range_format),
        ("Consistency across analyzers", test_consistency_across_analyzers),
        ("Large combination count", test_large_combination_count),
    ]

    passed = 0
    failed = 0

    for test_name, test_func in tests:
        if run_test(test_name, test_func):
            passed += 1
        else:
            failed += 1

    print("=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
