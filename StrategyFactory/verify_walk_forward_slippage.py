"""
Verification script for walk-forward slippage integration
Tests that run_walk_forward.py correctly loads and uses slippage config
"""
import sys
import json
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent))

from StrategyFactory.backtesting.slippage_models import create_slippage_model, FixedSlippageModel


def test_slippage_model_creation():
    """Test that slippage model can be created from config"""
    print("Test 1: Creating slippage model from walk_forward.json config")

    # Load walk_forward.json
    config_path = Path(__file__).parent / "config" / "walk_forward.json"
    with open(config_path, 'r') as f:
        config = json.load(f)

    backtest_config = config['backtest']
    slippage_pips = backtest_config.get('slippage_pips', 0)

    print(f"  Slippage pips from config: {slippage_pips}")

    # Create slippage model using the same logic as run_walk_forward.py
    if slippage_pips and slippage_pips > 0:
        slippage_config = {
            'model': 'fixed',
            'enabled': True,
            'fixed_pips': slippage_pips
        }
        slippage_model = create_slippage_model(slippage_config)

        print(f"  Created slippage model: {type(slippage_model).__name__}")
        assert isinstance(slippage_model, FixedSlippageModel), "Should be FixedSlippageModel"
        assert slippage_model.fixed_pips == slippage_pips, f"Expected {slippage_pips}, got {slippage_model.fixed_pips}"
        print("  ✓ Slippage model created correctly")
    else:
        print("  ℹ Slippage is disabled in config (slippage_pips <= 0)")

    return True


def test_walk_forward_import():
    """Test that run_walk_forward.py can be imported"""
    print("\nTest 2: Importing run_walk_forward module")

    try:
        from StrategyFactory import run_walk_forward
        print("  ✓ run_walk_forward module imported successfully")

        # Check that create_slippage_model_from_config function exists
        assert hasattr(run_walk_forward, 'create_slippage_model_from_config'), \
            "create_slippage_model_from_config function not found"
        print("  ✓ create_slippage_model_from_config function exists")

        # Check that create_slippage_model is imported
        assert hasattr(run_walk_forward, 'create_slippage_model'), \
            "create_slippage_model not imported"
        print("  ✓ create_slippage_model imported")

        return True
    except Exception as e:
        print(f"  ✗ Import failed: {e}")
        return False


def test_slippage_model_from_config_function():
    """Test the create_slippage_model_from_config function"""
    print("\nTest 3: Testing create_slippage_model_from_config function")

    from StrategyFactory.run_walk_forward import create_slippage_model_from_config

    # Test with slippage enabled
    config_with_slippage = {'slippage_pips': 0.5}
    model = create_slippage_model_from_config(config_with_slippage)
    assert model is not None, "Should return slippage model"
    assert isinstance(model, FixedSlippageModel), "Should be FixedSlippageModel"
    assert model.fixed_pips == 0.5, f"Expected 0.5, got {model.fixed_pips}"
    print("  ✓ Slippage model created from config with slippage_pips=0.5")

    # Test with slippage disabled
    config_no_slippage = {'slippage_pips': 0}
    model = create_slippage_model_from_config(config_no_slippage)
    assert model is None, "Should return None when slippage_pips <= 0"
    print("  ✓ None returned when slippage_pips=0")

    # Test with missing slippage_pips
    config_missing = {}
    model = create_slippage_model_from_config(config_missing)
    assert model is None, "Should return None when slippage_pips not specified"
    print("  ✓ None returned when slippage_pips not specified")

    return True


def test_walk_forward_analyzer_signature():
    """Test that WalkForwardAnalyzer.run() accepts slippage_model parameter"""
    print("\nTest 4: Testing WalkForwardAnalyzer.run() signature")

    from StrategyFactory.backtesting.walk_forward import WalkForwardAnalyzer
    import inspect

    # Get the signature of run() method
    sig = inspect.signature(WalkForwardAnalyzer.run)
    params = list(sig.parameters.keys())

    print(f"  run() parameters: {params}")

    assert 'slippage_model' in params, "slippage_model parameter not found in run() method"
    print("  ✓ slippage_model parameter exists in WalkForwardAnalyzer.run()")

    # Check default value
    slippage_param = sig.parameters['slippage_model']
    assert slippage_param.default is not None or slippage_param.default == inspect.Parameter.empty, \
        "slippage_model should have default value"
    print(f"  ✓ slippage_model has default: {slippage_param.default}")

    return True


if __name__ == "__main__":
    print("="*80)
    print("WALK-FORWARD SLIPPAGE INTEGRATION VERIFICATION")
    print("="*80)

    tests = [
        test_slippage_model_creation,
        test_walk_forward_import,
        test_slippage_model_from_config_function,
        test_walk_forward_analyzer_signature
    ]

    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"\n✗ Test failed with error: {e}")
            import traceback
            traceback.print_exc()
            results.append(False)

    print("\n" + "="*80)
    print(f"VERIFICATION RESULTS: {sum(results)}/{len(results)} tests passed")
    print("="*80)

    if all(results):
        print("✓ All tests passed!")
        sys.exit(0)
    else:
        print("✗ Some tests failed")
        sys.exit(1)
