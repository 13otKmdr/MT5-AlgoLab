"""
Unit tests for MT5 to Python transpiler tooling.

Tests the MQ5Parser, Python AST generator, and transpiler CLI.
Validates that transpiled code follows DiscoveryEngine patterns.
"""

import ast
import tempfile
from pathlib import Path

import numpy as np
import pytest

from tools.transpiler.mq5_parser import MQ5Parser, MQ5ParseResult
from tools.transpiler.python_ast_generator import (
    generate_indicator_ast,
    unparse_indicator_ast,
    GeneratorConfig
)
from tools.transpiler.transpile import (
    transpile_file,
    validate_generated_code,
    detect_indicator_type_from_path,
    get_output_path_from_input
)


# ============================================================================
# Test Fixtures
# ============================================================================

@pytest.fixture
def alma_mq5_path():
    """Path to ALMA.mq5 test file."""
    return Path("MT5/Indicators/StonehillFOREX/UntestedMT5/Baseline/ALMA/ALMA.mq5")


@pytest.fixture
def simple_mq5_content():
    """Simple MQL5 indicator content for testing."""
    return """//+------------------------------------------------------------------+
//|                                                  TestIndicator.mq5 |
//|                                   Copyright 2023, Test Author      |
//|                                               https://test.com     |
//+------------------------------------------------------------------+
#property copyright "Test Author"
#property link      "https://test.com"
#property version   "1.00"
#property description "Test Indicator"

//--- input parameters
input int      inp_period = 10;           // Period
input double   inp_multiplier = 2.0;      // Multiplier
input bool     inp_use_smooth = true;     // Use smoothing

//--- indicator buffers
double TestBuffer[];
double SignalBuffer[];

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   SetIndexBuffer(0, TestBuffer, IND_DATA);
   SetIndexBuffer(1, SignalBuffer, IND_DATA);
   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Custom indicator iteration function                              |
//+------------------------------------------------------------------+
int OnCalculate(const int rates_total,
                const int prev_calculated,
                const datetime &time[],
                const double &open[],
                const double &high[],
                const double &low[],
                const double &close[],
                const long &tick_volume[],
                const long &volume[],
                const int &spread[])
{
   // Calculation logic here
   return(rates_total);
}
"""


@pytest.fixture
def temp_mq5_file(simple_mq5_content):
    """Create a temporary .mq5 file for testing."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.mq5', delete=False, encoding='utf-8') as f:
        f.write(simple_mq5_content)
        temp_path = Path(f.name)

    yield temp_path

    # Cleanup
    if temp_path.exists():
        temp_path.unlink()


# ============================================================================
# MQ5Parser Tests
# ============================================================================

def test_parser_initialization():
    """Verify MQ5Parser can be instantiated."""
    parser = MQ5Parser()
    assert parser is not None


@pytest.mark.skipif(
    not Path("MT5/Indicators/StonehillFOREX/UntestedMT5/Baseline/ALMA/ALMA.mq5").exists(),
    reason="ALMA.mq5 test file not found"
)
def test_parser_parse_alma(alma_mq5_path):
    """Verify parser can extract metadata from ALMA.mq5."""
    parser = MQ5Parser()
    result = parser.parse_file(str(alma_mq5_path))

    # Check that parse result is returned
    assert isinstance(result, MQ5ParseResult)

    # Check metadata
    assert result.metadata.indicator_name != ""
    assert len(result.input_parameters) > 0
    assert len(result.buffers) > 0
    assert len(result.functions) > 0


def test_parser_parse_simple_indicator(temp_mq5_file):
    """Verify parser can extract basic information from simple indicator."""
    parser = MQ5Parser()
    result = parser.parse_file(str(temp_mq5_file))

    # Check metadata extraction
    assert result.metadata.copyright == "Test Author"
    assert result.metadata.link == "https://test.com"
    assert result.metadata.version == "1.00"

    # Check input parameters
    assert len(result.input_parameters) == 3
    param_names = [p.name for p in result.input_parameters]
    assert "inp_period" in param_names
    assert "inp_multiplier" in param_names
    assert "inp_use_smooth" in param_names

    # Check parameter types and defaults
    period_param = next(p for p in result.input_parameters if p.name == "inp_period")
    assert period_param.type == "int"
    assert period_param.default_value == "10"

    multiplier_param = next(p for p in result.input_parameters if p.name == "inp_multiplier")
    assert multiplier_param.type == "double"
    assert multiplier_param.default_value == "2.0"

    use_smooth_param = next(p for p in result.input_parameters if p.name == "inp_use_smooth")
    assert use_smooth_param.type == "bool"
    assert use_smooth_param.default_value == "true"


def test_parser_extract_functions(temp_mq5_file):
    """Verify parser extracts function information correctly."""
    parser = MQ5Parser()
    result = parser.parse_file(str(temp_mq5_file))

    # Check that functions are extracted
    assert len(result.functions) >= 2

    # Check OnInit handler
    init_funcs = [f for f in result.functions if f.name == "OnInit"]
    assert len(init_funcs) == 1
    assert init_funcs[0].is_handler is True

    # Check OnCalculate handler
    calc_funcs = [f for f in result.functions if f.name == "OnCalculate"]
    assert len(calc_funcs) == 1
    assert calc_funcs[0].is_handler is True


def test_parser_handles_nonexistent_file():
    """Verify parser handles missing files gracefully."""
    parser = MQ5Parser()
    with pytest.raises(FileNotFoundError):
        parser.parse_file("nonexistent_file.mq5")


# ============================================================================
# Python AST Generator Tests
# ============================================================================

def test_ast_generator_basic(simple_mq5_content):
    """Verify AST generator produces valid Python AST."""
    # Parse the simple indicator
    parser = MQ5Parser()

    # Create temp file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.mq5', delete=False, encoding='utf-8') as f:
        f.write(simple_mq5_content)
        temp_path = Path(f.name)

    try:
        parse_result = parser.parse_file(str(temp_path))

        # Generate Python AST
        python_ast = generate_indicator_ast(parse_result)

        # Check that AST is generated
        assert python_ast is not None
        assert isinstance(python_ast, ast.Module)

        # Check that module has a body
        assert len(python_ast.body) > 0

    finally:
        if temp_path.exists():
            temp_path.unlink()


def test_ast_generator_has_required_elements(simple_mq5_content):
    """Verify generated AST has required class structure."""
    parser = MQ5Parser()

    with tempfile.NamedTemporaryFile(mode='w', suffix='.mq5', delete=False, encoding='utf-8') as f:
        f.write(simple_mq5_content)
        temp_path = Path(f.name)

    try:
        parse_result = parser.parse_file(str(temp_path))
        python_ast = generate_indicator_ast(parse_result)

        # Find the class definition
        classes = [node for node in python_ast.body if isinstance(node, ast.ClassDef)]
        assert len(classes) == 1

        indicator_class = classes[0]

        # Check class has name property
        name_props = [node for node in indicator_class.body if isinstance(node, ast.FunctionDef) and node.name == "name"]
        assert len(name_props) == 1

        # Check class has type property
        type_props = [node for node in indicator_class.body if isinstance(node, ast.FunctionDef) and node.name == "type"]
        assert len(type_props) == 1

        # Check class has calculate method
        calculate_methods = [node for node in indicator_class.body if isinstance(node, ast.FunctionDef) and node.name == "calculate"]
        assert len(calculate_methods) == 1

        # Check calculate method signature
        calculate_method = calculate_methods[0]
        assert len(calculate_method.args.args) == 6  # self, open_p, high, low, close, volume
        assert calculate_method.args.kwarg is not None  # **kwargs

    finally:
        if temp_path.exists():
            temp_path.unlink()


def test_ast_unparse_generates_valid_code(simple_mq5_content):
    """Verify AST unparsing generates valid Python code."""
    parser = MQ5Parser()

    with tempfile.NamedTemporaryFile(mode='w', suffix='.mq5', delete=False, encoding='utf-8') as f:
        f.write(simple_mq5_content)
        temp_path = Path(f.name)

    try:
        parse_result = parser.parse_file(str(temp_path))
        python_ast = generate_indicator_ast(parse_result)

        # Unparse AST to source code
        source_code = unparse_indicator_ast(python_ast)

        # Check that code is generated
        assert source_code is not None
        assert len(source_code) > 0

        # Check that code is valid Python (compiles without errors)
        compiled = compile(source_code, '<string>', 'exec')
        assert compiled is not None

    finally:
        if temp_path.exists():
            temp_path.unlink()


def test_ast_generator_with_custom_config(simple_mq5_content):
    """Verify AST generator respects custom configuration."""
    parser = MQ5Parser()

    with tempfile.NamedTemporaryFile(mode='w', suffix='.mq5', delete=False, encoding='utf-8') as f:
        f.write(simple_mq5_content)
        temp_path = Path(f.name)

    try:
        parse_result = parser.parse_file(str(temp_path))

        # Generate with custom config
        config = GeneratorConfig(
            indicator_type="trigger",
            use_pandas=True,
            docstring="Custom test indicator"
        )
        python_ast = generate_indicator_ast(parse_result, config)

        # Check type is set correctly
        classes = [node for node in python_ast.body if isinstance(node, ast.ClassDef)]
        indicator_class = classes[0]

        type_props = [node for node in indicator_class.body if isinstance(node, ast.FunctionDef) and node.name == "type"]
        assert len(type_props) == 1

        # Check that pandas import is added if use_pandas is True
        imports = [node for node in python_ast.body if isinstance(node, ast.Import)]
        import_names = [alias.name for imp in imports for alias in imp.names]
        assert "pandas" in import_names or "pandas as pd" in import_names

    finally:
        if temp_path.exists():
            temp_path.unlink()


# ============================================================================
# Transpiler Validation Tests
# ============================================================================

def test_validate_generated_code_valid():
    """Verify validation accepts valid Python code."""
    valid_code = """
import numpy as np

class TestIndicator:
    def calculate(self, open_p, high, low, close, volume, **kwargs):
        return np.full_like(close, np.nan)
"""
    is_valid, error = validate_generated_code(valid_code)
    assert is_valid is True
    assert error == ""


def test_validate_generated_code_invalid():
    """Verify validation rejects invalid Python code."""
    invalid_code = """
import numpy as np

class TestIndicator
    def calculate(self, open_p, high, low, close, volume):  # Missing colon
        return np.full_like(close, np.nan)
"""
    is_valid, error = validate_generated_code(invalid_code)
    assert is_valid is False
    assert "Syntax error" in error


def test_detect_indicator_type_from_path():
    """Verify indicator type detection from file paths."""
    # Test baseline detection
    baseline_path = Path("MT5/Indicators/Baseline/ALMA/ALMA.mq5")
    detected_type = detect_indicator_type_from_path(baseline_path)
    assert detected_type == "baseline"

    # Test trigger detection
    trigger_path = Path("MT5/Indicators/Trigger/RSI/RSI.mq5")
    detected_type = detect_indicator_type_from_path(trigger_path)
    assert detected_type == "trigger"

    # Test trend detection (should map to baseline)
    trend_path = Path("MT5/Indicators/Trend/EMA/EMA.mq5")
    detected_type = detect_indicator_type_from_path(trend_path)
    assert detected_type == "baseline"

    # Test momentum detection (should map to trigger)
    momentum_path = Path("MT5/Indicators/Momentum/CCI/CCI.mq5")
    detected_type = detect_indicator_type_from_path(momentum_path)
    assert detected_type == "trigger"


def test_get_output_path_from_input():
    """Verify output path generation from input path."""
    input_path = Path("MT5/Indicators/Baseline/ALMA/ALMA.mq5")

    # Test baseline type
    output_path = get_output_path_from_input(input_path, "baseline")
    assert output_path == Path("DiscoveryEngine/indicators/baseline/alma.py")

    # Test trigger type
    output_path = get_output_path_from_input(input_path, "trigger")
    assert output_path == Path("DiscoveryEngine/indicators/trigger/alma.py")

    # Test invalid type
    with pytest.raises(ValueError):
        get_output_path_from_input(input_path, "invalid_type")


# ============================================================================
# End-to-End Transpilation Tests
# ============================================================================

@pytest.mark.skipif(
    not Path("MT5/Indicators/StonehillFOREX/UntestedMT5/Baseline/ALMA/ALMA.mq5").exists(),
    reason="ALMA.mq5 test file not found"
)
def test_transpile_alma_basic(alma_mq5_path):
    """Verify end-to-end transpilation of ALMA indicator."""
    source_code = transpile_file(
        input_path=alma_mq5_path,
        indicator_type="baseline",
        validate=False
    )

    # Check that code is generated
    assert source_code is not None
    assert len(source_code) > 0

    # Check that code is valid Python
    is_valid, _ = validate_generated_code(source_code)
    assert is_valid is True


def test_transpile_simple_indicator(temp_mq5_file):
    """Verify end-to-end transpilation of simple indicator."""
    source_code = transpile_file(
        input_path=temp_mq5_file,
        indicator_type="baseline",
        validate=True
    )

    # Check that code is generated
    assert source_code is not None
    assert len(source_code) > 0

    # Check that code is valid Python (validate=True ensures this)
    assert "class TestIndicator" in source_code or "class" in source_code
    assert "def calculate" in source_code


def test_transpile_with_output_file(temp_mq5_file):
    """Verify transpilation can write to output file."""
    with tempfile.TemporaryDirectory() as temp_dir:
        output_path = Path(temp_dir) / "test_indicator.py"

        source_code = transpile_file(
            input_path=temp_mq5_file,
            output_path=output_path,
            indicator_type="baseline"
        )

        # Check that file was created
        assert output_path.exists()

        # Check file contents
        file_contents = output_path.read_text(encoding='utf-8')
        assert file_contents == source_code
        assert "class" in file_contents
        assert "def calculate" in file_contents


def test_transpile_with_validation(temp_mq5_file):
    """Verify transpilation with validation enabled."""
    # This should succeed without errors
    source_code = transpile_file(
        input_path=temp_mq5_file,
        indicator_type="baseline",
        validate=True
    )

    assert source_code is not None
    assert len(source_code) > 0


def test_transpile_handles_missing_file():
    """Verify transpilation handles missing input file."""
    with pytest.raises(FileNotFoundError):
        transpile_file(
            input_path=Path("nonexistent.mq5"),
            indicator_type="baseline"
        )


# ============================================================================
# Generated Code Quality Tests
# ============================================================================

def test_generated_code_follows_discoveryengine_patterns(simple_mq5_content):
    """Verify generated code follows DiscoveryEngine indicator patterns."""
    parser = MQ5Parser()

    with tempfile.NamedTemporaryFile(mode='w', suffix='.mq5', delete=False, encoding='utf-8') as f:
        f.write(simple_mq5_content)
        temp_path = Path(f.name)

    try:
        parse_result = parser.parse_file(str(temp_path))
        python_ast = generate_indicator_ast(parse_result)
        source_code = unparse_indicator_ast(python_ast)

        # Check for required imports
        assert "import numpy" in source_code or "import np" in source_code

        # Check for BaseIndicator inheritance
        assert "BaseIndicator" in source_code

        # Check for required methods
        assert "def name" in source_code
        assert "def type" in source_code
        assert "def calculate" in source_code

        # Check for **kwargs in calculate signature
        assert "**kwargs" in source_code

        # Check for numpy array handling
        assert "np.full_like" in source_code or "np.array" in source_code

    finally:
        if temp_path.exists():
            temp_path.unlink()


def test_generated_code_compiles_and_imports(simple_mq5_content):
    """Verify generated code can be compiled (basic import test)."""
    parser = MQ5Parser()

    with tempfile.NamedTemporaryFile(mode='w', suffix='.mq5', delete=False, encoding='utf-8') as f:
        f.write(simple_mq5_content)
        temp_path = Path(f.name)

    try:
        parse_result = parser.parse_file(str(temp_path))
        python_ast = generate_indicator_ast(parse_result)
        source_code = unparse_indicator_ast(python_ast)

        # Compile the code
        compiled_code = compile(source_code, '<string>', 'exec')

        # Check compilation succeeded
        assert compiled_code is not None

        # Note: We can't actually import the class without proper module structure
        # but we can verify the code compiles without errors

    finally:
        if temp_path.exists():
            temp_path.unlink()


# ============================================================================
# Edge Case Tests
# ============================================================================

def test_parser_empty_file():
    """Verify parser handles empty file gracefully."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.mq5', delete=False, encoding='utf-8') as f:
        f.write("")
        temp_path = Path(f.name)

    try:
        parser = MQ5Parser()
        result = parser.parse_file(str(temp_path))

        # Should still return a result, even if empty
        assert result is not None
        assert isinstance(result, MQ5ParseResult)

    finally:
        if temp_path.exists():
            temp_path.unlink()


def test_parser_file_with_no_parameters():
    """Verify parser handles file with no input parameters."""
    content = """
//+------------------------------------------------------------------+
//|                                                NoParamsIndicator.mq5 |
//+------------------------------------------------------------------+
#property copyright "Test"

double Buffer[];

int OnInit()
{
   SetIndexBuffer(0, Buffer, IND_DATA);
   return(INIT_SUCCEEDED);
}

int OnCalculate(const int rates_total,
                const int prev_calculated,
                const double &open[],
                const double &high[],
                const double &low[],
                const double &close[])
{
   return(rates_total);
}
"""

    with tempfile.NamedTemporaryFile(mode='w', suffix='.mq5', delete=False, encoding='utf-8') as f:
        f.write(content)
        temp_path = Path(f.name)

    try:
        parser = MQ5Parser()
        result = parser.parse_file(str(temp_path))

        # Should have no input parameters
        assert len(result.input_parameters) == 0

        # But should still have buffers and functions
        assert len(result.buffers) > 0
        assert len(result.functions) > 0

    finally:
        if temp_path.exists():
            temp_path.unlink()


def test_ast_generator_no_parameters():
    """Verify AST generator handles indicator with no parameters."""
    content = """
//+------------------------------------------------------------------+
//|                                                NoParamsIndicator.mq5 |
//+------------------------------------------------------------------+
#property copyright "Test"

double Buffer[];

int OnInit()
{
   SetIndexBuffer(0, Buffer, IND_DATA);
   return(INIT_SUCCEEDED);
}

int OnCalculate(const int rates_total,
                const int prev_calculated,
                const double &close[])
{
   return(rates_total);
}
"""

    parser = MQ5Parser()

    with tempfile.NamedTemporaryFile(mode='w', suffix='.mq5', delete=False, encoding='utf-8') as f:
        f.write(content)
        temp_path = Path(f.name)

    try:
        parse_result = parser.parse_file(str(temp_path))
        python_ast = generate_indicator_ast(parse_result)
        source_code = unparse_indicator_ast(python_ast)

        # Should still generate valid code
        assert source_code is not None
        assert len(source_code) > 0

        # Check that code compiles
        is_valid, _ = validate_generated_code(source_code)
        assert is_valid is True

    finally:
        if temp_path.exists():
            temp_path.unlink()


def test_transpile_with_unicode_comments():
    """Verify transpiler handles Unicode characters in comments."""
    content = """
//+------------------------------------------------------------------+
//|                                                UnicodeIndicator.mq5 |
//|                                   Copyright © 2023, Tëst Äuthor |
//+------------------------------------------------------------------+
#property copyright "Tëst Äuthor"
#property description "Indicator with spëcial charactërs: ©, ®, ™"

input int inp_period = 10;

double Buffer[];

int OnInit()
{
   SetIndexBuffer(0, Buffer, IND_DATA);
   return(INIT_SUCCEEDED);
}

int OnCalculate(const int rates_total,
                const int prev_calculated,
                const double &close[])
{
   return(rates_total);
}
"""

    parser = MQ5Parser()

    with tempfile.NamedTemporaryFile(mode='w', suffix='.mq5', delete=False, encoding='utf-8') as f:
        f.write(content)
        temp_path = Path(f.name)

    try:
        parse_result = parser.parse_file(str(temp_path))
        python_ast = generate_indicator_ast(parse_result)
        source_code = unparse_indicator_ast(python_ast)

        # Should handle Unicode gracefully
        assert source_code is not None
        assert len(source_code) > 0

        # Check that code compiles
        is_valid, _ = validate_generated_code(source_code)
        assert is_valid is True

    finally:
        if temp_path.exists():
            temp_path.unlink()


# ============================================================================
# Integration Tests
# ============================================================================

@pytest.mark.skipif(
    not Path("MT5/Indicators/StonehillFOREX/UntestedMT5/Baseline/ALMA/ALMA.mq5").exists(),
    reason="ALMA.mq5 test file not found"
)
def test_integration_transpile_alma_with_validation(alma_mq5_path):
    """Integration test: Transpile ALMA with full validation."""
    # Transpile the file
    source_code = transpile_file(
        input_path=alma_mq5_path,
        indicator_type="baseline",
        validate=True
    )

    # Verify code quality
    assert source_code is not None
    assert len(source_code) > 0

    # Check for required patterns
    assert "class ALMA" in source_code or "class" in source_code
    assert "def calculate" in source_code
    assert "**kwargs" in source_code
    assert "np." in source_code  # NumPy usage

    # Verify compilation
    is_valid, _ = validate_generated_code(source_code)
    assert is_valid is True

    # Verify it follows DiscoveryEngine patterns
    assert "BaseIndicator" in source_code


def test_integration_full_workflow(temp_mq5_file):
    """Integration test: Full transpilation workflow from file to generated code."""
    # Step 1: Parse MQL5 file
    parser = MQ5Parser()
    parse_result = parser.parse_file(str(temp_mq5_file))

    assert parse_result is not None
    assert len(parse_result.input_parameters) == 3

    # Step 2: Generate Python AST
    config = GeneratorConfig(indicator_type="baseline")
    python_ast = generate_indicator_ast(parse_result, config)

    assert python_ast is not None
    assert isinstance(python_ast, ast.Module)

    # Step 3: Convert to source code
    source_code = unparse_indicator_ast(python_ast)

    assert source_code is not None
    assert len(source_code) > 0

    # Step 4: Validate generated code
    is_valid, error = validate_generated_code(source_code)
    assert is_valid, f"Generated code validation failed: {error}"

    # Step 5: Verify code follows patterns
    assert "import numpy" in source_code
    assert "BaseIndicator" in source_code
    assert "def calculate(self, open_p, high, low, close, volume, **kwargs)" in source_code
