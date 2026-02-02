"""
Python AST Generator for Indicator Code

Generates Python Abstract Syntax Trees (AST) for indicator classes
based on parsed MQL5 indicator structure. Follows the pattern of
existing DiscoveryEngine indicators (e.g., ALMA, RSI).

This module uses Python's built-in `ast` module to generate AST nodes,
which can be converted to source code using `ast.unparse()` (Python 3.9+).

Example:
    >>> from tools.transpiler.mq5_parser import MQ5Parser
    >>> from tools.transpiler.python_ast_generator import generate_indicator_ast
    >>>
    >>> # Parse MQL5 file
    >>> parser = MQ5Parser()
    >>> result = parser.parse_file('ALMA.mq5')
    >>>
    >>> # Generate Python AST
    >>> python_ast = generate_indicator_ast(result)
    >>>
    >>> # Convert to source code
    >>> import ast
    >>> source_code = ast.unparse(python_ast)
    >>> print(source_code)
"""

import ast
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

from .mq5_parser import MQ5ParseResult, InputParameter


@dataclass
class GeneratorConfig:
    """Configuration for Python AST generation."""

    indicator_type: str = "baseline"  # baseline, trigger, confirmation, volume
    use_pandas: bool = False  # Include pandas import if needed
    docstring: str = ""  # Optional docstring for the class
    author: str = ""  # Optional author metadata


def generate_indicator_ast(
    parse_result: MQ5ParseResult,
    config: Optional[GeneratorConfig] = None
) -> ast.Module:
    """
    Generate Python AST for an indicator class from MQ5 parse result.

    Creates a Python class that inherits from BaseIndicator following
    the pattern of existing DiscoveryEngine indicators.

    Args:
        parse_result: MQ5ParseResult from mq5_parser.MQ5Parser
        config: Optional GeneratorConfig with generation options

    Returns:
        ast.Module containing the indicator class definition

    Example:
        >>> parser = MQ5Parser()
        >>> result = parser.parse_file('ALMA.mq5')
        >>> python_ast = generate_indicator_ast(result)
        >>> import ast
        >>> code = ast.unparse(python_ast)
    """
    if config is None:
        config = GeneratorConfig()

    # Extract indicator name from metadata or generate from file path
    indicator_name = _extract_indicator_name(parse_result, config)

    # Build module body
    module_body = []

    # Generate imports (will be refined later based on file location)
    imports = _generate_imports(config)

    # Fix relative import level based on actual module structure
    # For transpiled indicators in DiscoveryEngine/indicators/category/
    # we need to go up one level to reach base.py
    for imp in imports:
        if isinstance(imp, ast.ImportFrom) and imp.module == "..base":
            imp.level = 2  # from ..base import BaseIndicator

    module_body.extend(imports)

    # Add class definition
    class_node = _generate_indicator_class(
        parse_result,
        indicator_name,
        config
    )
    module_body.append(class_node)

    # Create module
    module = ast.Module(
        body=module_body,
        type_ignores=[]
    )

    # Fix missing locations required by ast.unparse()
    ast.fix_missing_locations(module)

    return module


def _extract_indicator_name(parse_result: MQ5ParseResult, config: GeneratorConfig) -> str:
    """Extract indicator name from parse result or generate sensible default."""
    # Try metadata first
    if parse_result.metadata.indicator_name:
        name = parse_result.metadata.indicator_name
        # Clean up: remove spaces, special characters, and trailing punctuation
        name = name.replace(" ", "_").replace("-", "_")
        # Remove trailing parentheses, quotes, and other punctuation
        name = name.rstrip('(\'"`').strip()
        # Remove any remaining parentheses from the middle
        name = name.replace("(", "").replace(")", "")
        return name.upper()

    # Try to extract from file path
    if parse_result.file_path:
        from pathlib import Path
        filename = Path(parse_result.file_path).stem
        return filename.upper()

    # Fallback
    return "INDICATOR"


def _generate_imports(config: GeneratorConfig) -> List[ast.stmt]:
    """Generate import statements for the indicator module."""
    imports = []

    # Import BaseIndicator (relative import: from ..base import BaseIndicator)
    imports.append(
        ast.ImportFrom(
            module="base",
            names=[ast.alias(name="BaseIndicator", asname=None)],
            level=2  # level=2 means "..base" (go up two levels from current module)
        )
    )

    # Import numpy (always required)
    imports.append(
        ast.Import(
            names=[ast.alias(name="numpy", asname="np")]
        )
    )

    # Import pandas if needed
    if config.use_pandas:
        imports.append(
            ast.Import(
                names=[ast.alias(name="pandas", asname="pd")]
            )
        )

    return imports


def _generate_indicator_class(
    parse_result: MQ5ParseResult,
    class_name: str,
    config: GeneratorConfig
) -> ast.ClassDef:
    """
    Generate indicator class definition.

    Creates a class with:
    - Inheritance from BaseIndicator
    - `name` property returning the indicator name
    - `type` property returning the indicator type
    - `calculate` method with proper signature
    """
    # Class body
    body = []

    # Add docstring if provided
    if config.docstring:
        body.append(
            ast.Expr(
                value=ast.Constant(value=config.docstring)
            )
        )

    # Add name property
    body.append(_generate_name_property(class_name))

    # Add type property
    body.append(_generate_type_property(config.indicator_type))

    # Add calculate method
    calculate_method = _generate_calculate_method(parse_result, config)
    body.append(calculate_method)

    # Create class definition
    class_def = ast.ClassDef(
        name=class_name,
        bases=[ast.Name(id="BaseIndicator", ctx=ast.Load())],
        keywords=[],
        body=body,
        decorator_list=[]
    )

    return class_def


def _generate_name_property(indicator_name: str) -> ast.FunctionDef:
    """Generate the `name` property method."""
    return ast.FunctionDef(
        name="name",
        args=ast.arguments(
            posonlyargs=[],
            args=[
                ast.arg(arg="self", annotation=None)
            ],
            kwonlyargs=[],
            kw_defaults=[],
            defaults=[]
        ),
        body=[
            ast.Return(
                value=ast.Constant(value=indicator_name)
            )
        ],
        decorator_list=[
            ast.Name(id="property", ctx=ast.Load())
        ],
        returns=None,
        type_comment=None
    )


def _generate_type_property(indicator_type: str) -> ast.FunctionDef:
    """Generate the `type` property method."""
    return ast.FunctionDef(
        name="type",
        args=ast.arguments(
            posonlyargs=[],
            args=[
                ast.arg(arg="self", annotation=None)
            ],
            kwonlyargs=[],
            kw_defaults=[],
            defaults=[]
        ),
        body=[
            ast.Return(
                value=ast.Constant(value=indicator_type)
            )
        ],
        decorator_list=[
            ast.Name(id="property", ctx=ast.Load())
        ],
        returns=None,
        type_comment=None
    )


def _generate_calculate_method(
    parse_result: MQ5ParseResult,
    config: GeneratorConfig
) -> ast.FunctionDef:
    """
    Generate the `calculate` method with proper signature.

    The calculate method signature is:
        def calculate(self, open_p, high, low, close, volume, **kwargs):
            # ... implementation

    Indicator-specific parameters are extracted from **kwargs in the body.
    """
    # Standard OHLCV parameters
    standard_params = [
        ast.arg(arg="open_p", annotation=None),
        ast.arg(arg="high", annotation=None),
        ast.arg(arg="low", annotation=None),
        ast.arg(arg="close", annotation=None),
        ast.arg(arg="volume", annotation=None),
    ]

    # Add **kwargs for indicator-specific parameters
    kwargs_arg = ast.arg(arg="kwargs", annotation=None)

    # Method body - placeholder implementation
    # In a full transpiler, this would contain actual conversion logic
    body = _generate_calculate_body(parse_result, config)

    return ast.FunctionDef(
        name="calculate",
        args=ast.arguments(
            posonlyargs=[],
            args=[
                ast.arg(arg="self", annotation=None)
            ] + standard_params,
            kwonlyargs=[],  # No keyword-only args (just **kwargs)
            kw_defaults=[],
            defaults=[],
            kwarg=kwargs_arg  # This creates **kwargs
        ),
        body=body,
        decorator_list=[],
        returns=None,
        type_comment=None
    )


def _generate_indicator_parameters(parse_result: MQ5ParseResult) -> List[ast.arg]:
    """
    Generate indicator-specific parameters from MQL5 input parameters.

    Converts MQL5 parameters like:
        input int period = 9;
    To Python parameters with defaults:
        period=9
    """
    params = []

    for param in parse_result.input_parameters:
        # Skip standard OHLCV parameters if they appear
        if param.name.lower() in ["open", "high", "low", "close", "volume"]:
            continue

        # Convert default value from MQL5 to Python
        default_value = _convert_default_value(param.default_value, param.type)

        # Create parameter annotation (optional type hint)
        annotation = _infer_type_annotation(param.type)

        params.append(
            ast.arg(
                arg=param.name,
                annotation=annotation
            )
        )

    return params


def _convert_default_value(mql5_value: str, mql5_type: str) -> ast.Constant:
    """
    Convert MQL5 default value to Python AST constant.

    Examples:
        "9" -> 9
        "0.85" -> 0.85
        "true" -> True
        "false" -> False
    """
    value = mql5_value.strip()

    # Boolean
    if value.lower() == "true":
        return ast.Constant(value=True)
    if value.lower() == "false":
        return ast.Constant(value=False)

    # String (remove quotes if present)
    if value.startswith('"') and value.endswith('"'):
        return ast.Constant(value=value[1:-1])

    # Numeric
    try:
        if "." in value or "e" in value.lower():
            return ast.Constant(value=float(value))
        else:
            return ast.Constant(value=int(value))
    except ValueError:
        # Fallback: keep as string
        return ast.Constant(value=value)


def _infer_type_annotation(mql5_type: str) -> Optional[ast.Name]:
    """
    Infer Python type annotation from MQL5 type.

    Examples:
        int -> ast.Name("int")
        double -> ast.Name("float")
        bool -> ast.Name("bool")
        string -> ast.Name("str")
    """
    type_map = {
        "int": "int",
        "long": "int",
        "short": "int",
        "double": "float",
        "float": "float",
        "bool": "bool",
        "string": "str",
        "color": "int",  # MQL5 color is int
    }

    # Handle template types like " ENUM_APPLIED_VOLUME"
    base_type = mql5_type.split("<")[0].strip().lower()

    python_type = type_map.get(base_type)
    if python_type:
        return ast.Name(id=python_type, ctx=ast.Load())

    return None


def _generate_calculate_body(
    parse_result: MQ5ParseResult,
    config: GeneratorConfig
) -> List[ast.stmt]:
    """
    Generate the body of the calculate method.

    This is a placeholder implementation that generates a stub.
    In a full transpiler, this would convert the MQL5 OnCalculate
    logic to Python using numpy operations.

    Current implementation:
    1. Extracts parameters from kwargs
    2. Creates result array (same shape as close)
    3. Returns result (filled with NaN as placeholder)
    """
    body = []

    # Extract indicator-specific parameters from kwargs
    for param in parse_result.input_parameters:
        if param.name.lower() not in ["open", "high", "low", "close", "volume"]:
            extract_stmt = ast.Assign(
                targets=[
                    ast.Name(id=param.name, ctx=ast.Store())
                ],
                value=ast.Call(
                    func=ast.Attribute(
                        value=ast.Name(id="kwargs", ctx=ast.Load()),
                        attr="get",
                        ctx=ast.Load()
                    ),
                    args=[
                        ast.Constant(value=param.name),
                        _convert_default_value(param.default_value, param.type)
                    ],
                    keywords=[]
                )
            )
            body.append(extract_stmt)

    # Create result array initialized with NaN
    result_init = ast.Assign(
        targets=[
            ast.Name(id="result", ctx=ast.Store())
        ],
        value=ast.Call(
            func=ast.Attribute(
                value=ast.Name(id="np", ctx=ast.Load()),
                attr="full_like",
                ctx=ast.Load()
            ),
            args=[
                ast.Name(id="close", ctx=ast.Load()),
                ast.Constant(value=float('nan'))
            ],
            keywords=[]
        )
    )
    body.append(result_init)

    # Add TODO comment for manual implementation
    # Note: We can't add actual comments in AST, so we use a string expression
    # that will be formatted nicely by ast.unparse()
    body.append(
        ast.Expr(
            value=ast.Constant(
                value="TODO: Implement indicator calculation logic. "
                      "This is a placeholder generated by the transpiler. "
                      "Convert the MQL5 OnCalculate function to Python here. "
                      "Use numpy operations for vectorization (no Python loops over arrays)."
            )
        )
    )

    # Return result
    body.append(
        ast.Return(
            value=ast.Name(id="result", ctx=ast.Load())
        )
    )

    return body


def unparse_indicator_ast(module_ast: ast.Module) -> str:
    """
    Convert Python AST module to source code string.

    Wrapper around ast.unparse() with error handling.

    Args:
        module_ast: AST Module node from generate_indicator_ast()

    Returns:
        str: Python source code

    Raises:
        ValueError: If AST cannot be unparsed
    """
    try:
        source = ast.unparse(module_ast)
        return source
    except Exception as e:
        raise ValueError(f"Failed to unparse AST: {e}") from e


def main():
    """CLI entry point for testing the AST generator."""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python python_ast_generator.py <path-to-mq5-file>")
        print("\nExample:")
        print("  python python_ast_generator.py ALMA.mq5")
        print("\nThis will parse the MQL5 file and generate Python code.")
        sys.exit(1)

    from .mq5_parser import MQ5Parser

    file_path = sys.argv[1]

    try:
        # Parse MQL5 file
        print(f"Parsing {file_path}...")
        parser = MQ5Parser()
        result = parser.parse_file(file_path)
        print(f"✓ Parsed {result.metadata.indicator_name or 'Unknown'}")

        # Generate Python AST
        print("Generating Python AST...")
        config = GeneratorConfig(
            indicator_type="baseline",  # TODO: auto-detect from category
            use_pandas=False
        )
        module_ast = generate_indicator_ast(result, config)
        print("✓ Generated AST")

        # Convert to source code
        print("\n" + "=" * 70)
        print("Generated Python Code:")
        print("=" * 70)
        source = unparse_indicator_ast(module_ast)
        print(source)
        print("=" * 70)

        # Optionally write to file
        output_path = file_path.replace('.mq5', '.py')
        write_choice = input(f"\nWrite to {output_path}? (y/n): ").strip().lower()
        if write_choice == 'y':
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(source)
            print(f"✓ Written to {output_path}")

    except FileNotFoundError as e:
        print(f"✗ Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
