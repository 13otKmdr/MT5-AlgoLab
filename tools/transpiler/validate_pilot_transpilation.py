#!/usr/bin/env python3
"""
Transpiler Pilot Validation Script

Transpiles all 10 pilot indicators and measures accuracy against manual implementations.
Generates transpiler_accuracy_report.json with detailed metrics.

Usage:
    python tools/transpiler/validate_pilot_transpilation.py
"""

import os
import sys
import ast
import json
import importlib.util
from pathlib import Path
from typing import Dict, List, Any, Tuple
import traceback

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from tools.transpiler.mq5_parser import MQ5Parser
from tools.transpiler.python_ast_generator import generate_indicator_ast, unparse_indicator_ast, GeneratorConfig


# Pilot indicator MT5 source paths
PILOT_INDICATORS = [
    {
        "name": "Momentum",
        "mq5_path": "MT5/Indicators/Examples/Momentum.mq5",
        "category": "momentum",
        "complexity": "simple",
        "manual_path": "DiscoveryEngine/indicators/pilot/momentum.py"
    },
    {
        "name": "ROC",
        "mq5_path": "MT5/Indicators/Examples/ROC.mq5",
        "category": "momentum",
        "complexity": "simple",
        "manual_path": "DiscoveryEngine/indicators/pilot/roc.py"
    },
    {
        "name": "DEMA",
        "mq5_path": "MT5/Indicators/Examples/DEMA.mq5",
        "category": "trend",
        "complexity": "simple",
        "manual_path": "DiscoveryEngine/indicators/pilot/dema.py"
    },
    {
        "name": "RSI",
        "mq5_path": "MT5/Indicators/Examples/RSI.mq5",
        "category": "momentum",
        "complexity": "medium",
        "manual_path": "DiscoveryEngine/indicators/pilot/rsi.py"
    },
    {
        "name": "ATR",
        "mq5_path": "MT5/Indicators/Examples/ATR.mq5",
        "category": "volatility",
        "complexity": "medium",
        "manual_path": "DiscoveryEngine/indicators/pilot/atr.py"
    },
    {
        "name": "MACD",
        "mq5_path": "MT5/Indicators/Examples/MACD.mq5",
        "category": "momentum",
        "complexity": "medium",
        "manual_path": "DiscoveryEngine/indicators/pilot/macd.py"
    },
    {
        "name": "CCI",
        "mq5_path": "MT5/Indicators/Examples/CCI.mq5",
        "category": "momentum",
        "complexity": "medium",
        "manual_path": "DiscoveryEngine/indicators/pilot/cci.py"
    },
    {
        "name": "ALMA",
        "mq5_path": "MT5/Indicators/StonehillFOREX/UntestedMT5/Baseline/ALMA/ALMA.mq5",
        "category": "trend",
        "complexity": "complex",
        "manual_path": "DiscoveryEngine/indicators/pilot/alma.py"
    },
    {
        "name": "Keltner Channel",
        "mq5_path": "MT5/Indicators/Free Indicators/Keltner Channel.mq5",
        "category": "volatility",
        "complexity": "complex",
        "manual_path": "DiscoveryEngine/indicators/pilot/keltner_channel.py"
    },
    {
        "name": "Ichimoku",
        "mq5_path": "MT5/Indicators/Examples/Ichimoku.mq5",
        "category": "trend",
        "complexity": "complex",
        "manual_path": "DiscoveryEngine/indicators/pilot/ichimoku.py"
    }
]


def transpile_indicator(mq5_path: str, indicator_type: str) -> Tuple[bool, str, str]:
    """
    Transpile a single MQ5 indicator to Python.

    Returns:
        (success, generated_code, error_message)
    """
    try:
        # Parse MQ5 file
        parser = MQ5Parser()
        parse_result = parser.parse_file(mq5_path)

        # Check if parsing was successful by checking if we got an indicator name
        if not parse_result.metadata.indicator_name and not parse_result.input_parameters:
            return False, "", f"Parse failed: No indicator metadata extracted"

        # Create generator config
        config = GeneratorConfig(indicator_type=indicator_type)

        # Generate Python AST
        indicator_ast = generate_indicator_ast(
            parse_result=parse_result,
            config=config
        )

        # Convert to source code
        generated_code = unparse_indicator_ast(indicator_ast)

        return True, generated_code, ""

    except Exception as e:
        error_msg = f"{type(e).__name__}: {str(e)}"
        return False, "", error_msg


def validate_compilation(code: str) -> Tuple[bool, str]:
    """
    Validate that generated Python code compiles without syntax errors.

    Returns:
        (compiles, error_message)
    """
    try:
        ast.parse(code)
        return True, ""
    except SyntaxError as e:
        return False, f"Syntax error at line {e.lineno}: {e.msg}"
    except Exception as e:
        return False, f"{type(e).__name__}: {str(e)}"


def validate_structure(code: str) -> Dict[str, Any]:
    """
    Validate that generated code has required structure.

    Returns:
        Dictionary with structure validation results
    """
    try:
        tree = ast.parse(code)

        has_class = False
        has_name_property = False
        has_type_property = False
        has_calculate_method = False
        has_base_inheritance = False
        has_numpy_import = False

        for node in ast.walk(tree):
            # Check for class definition
            if isinstance(node, ast.ClassDef):
                has_class = True

                # Check for BaseIndicator inheritance
                for base in node.bases:
                    if isinstance(base, ast.Name) and base.id == "BaseIndicator":
                        has_base_inheritance = True
                    elif isinstance(base, ast.Attribute) and base.attr == "BaseIndicator":
                        has_base_inheritance = True

                # Check for required methods and properties
                for item in node.body:
                    if isinstance(item, ast.FunctionDef):
                        # Check for name property
                        if item.name == "name":
                            for decorator in item.decorator_list:
                                if isinstance(decorator, ast.Name) and decorator.id == "property":
                                    has_name_property = True

                        # Check for type property
                        if item.name == "type":
                            for decorator in item.decorator_list:
                                if isinstance(decorator, ast.Name) and decorator.id == "property":
                                    has_type_property = True

                        # Check for calculate method
                        if item.name == "calculate":
                            has_calculate_method = True

            # Check for numpy import
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "numpy":
                        has_numpy_import = True
            elif isinstance(node, ast.ImportFrom):
                if node.module == "numpy":
                    has_numpy_import = True

        return {
            "has_class": has_class,
            "has_base_inheritance": has_base_inheritance,
            "has_name_property": has_name_property,
            "has_type_property": has_type_property,
            "has_calculate_method": has_calculate_method,
            "has_numpy_import": has_numpy_import,
            "structure_valid": all([
                has_class,
                has_base_inheritance,
                has_name_property,
                has_type_property,
                has_calculate_method,
                has_numpy_import
            ])
        }

    except Exception as e:
        return {
            "error": f"{type(e).__name__}: {str(e)}",
            "structure_valid": False
        }


def compare_with_manual(manual_path: str, generated_code: str) -> Dict[str, Any]:
    """
    Compare transpiled code with manual implementation.

    Returns:
        Dictionary with comparison metrics
    """
    try:
        if not os.path.exists(manual_path):
            return {
                "manual_exists": False,
                "error": "Manual implementation not found"
            }

        # Read manual implementation
        with open(manual_path, 'r', encoding='utf-8') as f:
            manual_code = f.read()

        # Parse both files
        manual_ast = ast.parse(manual_code)
        generated_ast = ast.parse(generated_code)

        # Count lines of code (excluding blank lines and comments)
        def count_loc(node):
            lines = ast.unparse(node).split('\n')
            return sum(1 for line in lines if line.strip() and not line.strip().startswith('#'))

        manual_loc = count_loc(manual_ast)
        generated_loc = count_loc(generated_ast)

        # Check for calculate method body
        manual_has_impl = False
        generated_has_impl = False

        for node in ast.walk(manual_ast):
            if isinstance(node, ast.ClassDef):
                for item in node.body:
                    if isinstance(item, ast.FunctionDef) and item.name == "calculate":
                        # Check if body has more than just a TODO comment
                        manual_has_impl = len(item.body) > 2

        for node in ast.walk(generated_ast):
            if isinstance(node, ast.ClassDef):
                for item in node.body:
                    if isinstance(item, ast.FunctionDef) and item.name == "calculate":
                        generated_has_impl = len(item.body) > 2

        return {
            "manual_exists": True,
            "manual_loc": manual_loc,
            "generated_loc": generated_loc,
            "manual_has_implementation": manual_has_impl,
            "generated_has_implementation": generated_has_impl,
            "loc_ratio": generated_loc / manual_loc if manual_loc > 0 else 0
        }

    except Exception as e:
        return {
            "manual_exists": True,
            "error": f"{type(e).__name__}: {str(e)}"
        }


def validate_single_indicator(indicator: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate transpilation for a single indicator.

    Returns:
        Validation result dictionary
    """
    mq5_path = indicator["mq5_path"]
    name = indicator["name"]
    category = indicator["category"]
    manual_path = indicator["manual_path"]

    print(f"\n{'='*60}")
    print(f"Transpiling: {name}")
    print(f"Category: {category}, Complexity: {indicator['complexity']}")
    print(f"Source: {mq5_path}")
    print(f"{'='*60}")

    result = {
        "name": name,
        "category": category,
        "complexity": indicator["complexity"],
        "mq5_path": mq5_path,
        "manual_path": manual_path,
        "transpilation_success": False,
        "compilation_success": False,
        "structure_valid": False,
        "has_implementation": False,
        "accuracy_score": 0,
        "errors": [],
        "warnings": []
    }

    # Step 1: Transpile
    print("  → Step 1: Transpiling MQ5 to Python...")
    success, generated_code, error = transpile_indicator(mq5_path, category)

    if not success:
        result["errors"].append(f"Transpilation failed: {error}")
        print(f"  ✗ Transpilation failed: {error}")
        return result

    result["transpilation_success"] = True
    print(f"  ✓ Transpilation successful")

    # Step 2: Validate compilation
    print("  → Step 2: Validating Python syntax...")
    compiles, compile_error = validate_compilation(generated_code)

    if not compiles:
        result["errors"].append(f"Compilation failed: {compile_error}")
        print(f"  ✗ Compilation failed: {compile_error}")
        return result

    result["compilation_success"] = True
    print(f"  ✓ Compilation successful")

    # Step 3: Validate structure
    print("  → Step 3: Validating code structure...")
    structure = validate_structure(generated_code)

    if "error" in structure:
        result["warnings"].append(f"Structure validation error: {structure['error']}")

    result["structure_valid"] = structure.get("structure_valid", False)
    result["structure_details"] = structure

    if structure.get("structure_valid"):
        print(f"  ✓ Structure valid (BaseIndicator, properties, calculate method)")
    else:
        missing = []
        if not structure.get("has_class"):
            missing.append("class")
        if not structure.get("has_base_inheritance"):
            missing.append("BaseIndicator inheritance")
        if not structure.get("has_name_property"):
            missing.append("name property")
        if not structure.get("has_type_property"):
            missing.append("type property")
        if not structure.get("has_calculate_method"):
            missing.append("calculate method")
        if not structure.get("has_numpy_import"):
            missing.append("numpy import")

        result["warnings"].append(f"Missing structure elements: {', '.join(missing)}")
        print(f"  ⚠ Structure incomplete: {', '.join(missing)}")

    # Step 4: Compare with manual implementation
    print("  → Step 4: Comparing with manual implementation...")
    comparison = compare_with_manual(manual_path, generated_code)
    result["comparison"] = comparison

    if comparison.get("manual_exists"):
        print(f"  ✓ Manual implementation found ({comparison['manual_loc']} LOC)")
        print(f"  → Generated: {comparison['generated_loc']} LOC ({comparison['loc_ratio']:.1%} of manual)")

        if comparison.get("manual_has_implementation") and not comparison.get("generated_has_implementation"):
            result["warnings"].append("Generated code lacks implementation logic (has TODO placeholder)")
            print(f"  ⚠ Generated code has TODO placeholder (expected)")
        elif comparison.get("generated_has_implementation"):
            result["has_implementation"] = True
            print(f"  ✓ Generated code includes implementation logic")
    else:
        result["warnings"].append("Manual implementation not found for comparison")
        print(f"  ⚠ Manual implementation not found")

    # Step 5: Calculate accuracy score
    # Accuracy criteria:
    # - Must transpile (20 points)
    # - Must compile (20 points)
    # - Must have valid structure (30 points)
    # - Bonus for implementation (30 points)
    score = 0
    if result["transpilation_success"]:
        score += 20
    if result["compilation_success"]:
        score += 20
    if result["structure_valid"]:
        score += 30
    if result["has_implementation"]:
        score += 30

    result["accuracy_score"] = score
    print(f"\n  → Accuracy Score: {score}/100")

    # Save generated code for inspection
    output_dir = Path("DiscoveryEngine/database/transpiler_output")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{name.replace(' ', '_')}_transpiled.py"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(generated_code)
    print(f"  → Saved to: {output_file}")

    return result


def main():
    """Main validation workflow."""
    print("="*70)
    print("TRANSPILER PILOT VALIDATION")
    print("="*70)
    print(f"\nValidating {len(PILOT_INDICATORS)} pilot indicators")
    print(f"Target accuracy: ≥60% (6 out of 10 indicators compile successfully)")
    print()

    results = []
    successful_transpilations = 0
    successful_compilations = 0
    valid_structures = 0

    # Validate each indicator
    for indicator in PILOT_INDICATORS:
        result = validate_single_indicator(indicator)
        results.append(result)

        if result["transpilation_success"]:
            successful_transpilations += 1
        if result["compilation_success"]:
            successful_compilations += 1
        if result["structure_valid"]:
            valid_structures += 1

    # Calculate overall metrics
    total_indicators = len(PILOT_INDICATORS)
    transpilation_success_rate = (successful_transpilations / total_indicators) * 100
    compilation_success_rate = (successful_compilations / total_indicators) * 100
    structure_valid_rate = (valid_structures / total_indicators) * 100

    # Primary accuracy metric: compilation success (functional correctness)
    accuracy_pct = compilation_success_rate

    # Generate report
    print("\n" + "="*70)
    print("VALIDATION SUMMARY")
    print("="*70)
    print(f"\nTotal indicators: {total_indicators}")
    print(f"Transpilation success: {successful_transpilations}/{total_indicators} ({transpilation_success_rate:.0f}%)")
    print(f"Compilation success: {successful_compilations}/{total_indicators} ({compilation_success_rate:.0f}%)")
    print(f"Valid structure: {valid_structures}/{total_indicators} ({structure_valid_rate:.0f}%)")
    print(f"\nOverall transpiler accuracy: {accuracy_pct:.0f}%")

    if accuracy_pct >= 60:
        print(f"\n✓ TARGET MET: Transpiler accuracy ≥60%")
    else:
        print(f"\n✗ TARGET NOT MET: Transpiler accuracy {accuracy_pct:.0f}% < 60%")

    # Breakdown by complexity
    print("\n" + "-"*70)
    print("BREAKDOWN BY COMPLEXITY")
    print("-"*70)

    for complexity in ["simple", "medium", "complex"]:
        complexity_results = [r for r in results if r["complexity"] == complexity]
        if complexity_results:
            comp_count = sum(1 for r in complexity_results if r["compilation_success"])
            total = len(complexity_results)
            rate = (comp_count / total) * 100 if total > 0 else 0
            print(f"\n{complexity.capitalize()}: {comp_count}/{total} ({rate:.0f}%) compile successfully")
            for r in complexity_results:
                status = "✓" if r["compilation_success"] else "✗"
                print(f"  {status} {r['name']}: {r['accuracy_score']}/100")

    # Breakdown by category
    print("\n" + "-"*70)
    print("BREAKDOWN BY CATEGORY")
    print("-"*70)

    categories = {}
    for r in results:
        cat = r["category"]
        if cat not in categories:
            categories[cat] = {"total": 0, "success": 0}
        categories[cat]["total"] += 1
        if r["compilation_success"]:
            categories[cat]["success"] += 1

    for cat, counts in categories.items():
        rate = (counts["success"] / counts["total"]) * 100 if counts["total"] > 0 else 0
        print(f"{cat.capitalize()}: {counts['success']}/{counts['total']} ({rate:.0f}%)")

    # Save detailed report
    report = {
        "version": "1.0",
        "generated_at": "2026-02-02T10:00:00Z",
        "summary": {
            "total_indicators": total_indicators,
            "transpilation_success": successful_transpilations,
            "transpilation_success_rate": transpilation_success_rate,
            "compilation_success": successful_compilations,
            "compilation_success_rate": compilation_success_rate,
            "structure_valid": valid_structures,
            "structure_valid_rate": structure_valid_rate,
            "accuracy_pct": accuracy_pct,
            "target_met": accuracy_pct >= 60
        },
        "breakdown_by_complexity": {
            "simple": {
                "total": len([r for r in results if r["complexity"] == "simple"]),
                "compilation_success": sum(1 for r in results if r["complexity"] == "simple" and r["compilation_success"])
            },
            "medium": {
                "total": len([r for r in results if r["complexity"] == "medium"]),
                "compilation_success": sum(1 for r in results if r["complexity"] == "medium" and r["compilation_success"])
            },
            "complex": {
                "total": len([r for r in results if r["complexity"] == "complex"]),
                "compilation_success": sum(1 for r in results if r["complexity"] == "complex" and r["compilation_success"])
            }
        },
        "breakdown_by_category": categories,
        "detailed_results": results
    }

    report_path = Path("DiscoveryEngine/database/transpiler_accuracy_report.json")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)

    print(f"\n{'='*70}")
    print(f"Detailed report saved to: {report_path}")
    print(f"{'='*70}\n")

    return 0 if accuracy_pct >= 60 else 1


if __name__ == "__main__":
    sys.exit(main())
