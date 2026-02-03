#!/usr/bin/env python
"""
Regenerate all __init__.py files based on actual indicator files.
Only imports from files that actually exist.
"""
import os
import re
import ast
import sys

sys.path.insert(0, '.')

def extract_class_name(filepath):
    """Extract the actual class name from a Python file."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        tree = ast.parse(content)
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                for base in node.bases:
                    if isinstance(base, ast.Name) and base.id == 'BaseIndicator':
                        return node.name
                    elif isinstance(base, ast.Attribute) and base.attr == 'BaseIndicator':
                        return node.name
        return None
    except Exception as e:
        print(f"  ERROR parsing {filepath}: {e}")
        return None

def regenerate_init_file(category_path, category_name):
    """Regenerate __init__.py for a category from scratch."""
    init_file = os.path.join(category_path, '__init__.py')

    # Get all .py files except __init__.py
    files = []
    for filename in os.listdir(category_path):
        if filename.endswith('.py') and filename != '__init__.py':
            filepath = os.path.join(category_path, filename)
            if os.path.isfile(filepath):
                files.append(filepath)

    # Sort files
    files.sort()

    # Extract module names and class names
    imports = []
    for filepath in files:
        module_name = os.path.basename(filepath)[:-3]  # Remove .py
        class_name = extract_class_name(filepath)

        if class_name:
            imports.append((module_name, class_name))
            print(f"  {category_name}/{module_name}.py: {class_name}")
        else:
            print(f"  WARNING: No class found in {filepath}")

    # Generate new __init__.py content
    content = f"""\"\"\"
{category_name.capitalize()} Indicators
Ported from MT5 .mq5 indicators using transpiler tool.
\"\"\"

"""

    # Add imports
    for module_name, class_name in imports:
        # Handle special characters in module names
        module_name_clean = module_name.replace('(', '_').replace(')', '_').replace('-', '_').replace(' ', '_')
        content += f"from .{module_name_clean} import {class_name}\n"

    # Add __all__
    content += "\n__all__ = [\n"
    for module_name, class_name in imports:
        content += f"    '{class_name}',\n"
    content += "]\n"

    # Write back
    with open(init_file, 'w', encoding='utf-8') as f:
        f.write(content)

    print(f"Regenerated {init_file} with {len(imports)} indicators")
    return True

def main():
    """Regenerate all category __init__.py files."""
    indicators_base = 'DiscoveryEngine/indicators'

    categories = {
        'trend': 'Trend',
        'momentum': 'Momentum',
        'volatility': 'Volatility',
        'volume': 'Volume',
        'pilot': 'Pilot'
    }

    for category, display_name in categories.items():
        category_path = os.path.join(indicators_base, category)

        if os.path.exists(category_path):
            print(f"\n{'='*70}")
            print(f"Regenerating {display_name} indicators")
            print(f"{'='*70}")
            regenerate_init_file(category_path, category)

    print(f"\n{'='*70}")
    print("All __init__.py files regenerated!")
    print(f"{'='*70}")

if __name__ == '__main__':
    main()
