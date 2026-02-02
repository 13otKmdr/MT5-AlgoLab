#!/usr/bin/env python
"""
Fix indicator imports in __init__.py files to match actual class names.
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

        # Parse the file
        tree = ast.parse(content)

        # Find the first class that inherits from BaseIndicator
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                for base in node.bases:
                    if isinstance(base, ast.Name) and base.id == 'BaseIndicator':
                        return node.name
                    elif isinstance(base, ast.Attribute) and base.attr == 'BaseIndicator':
                        return node.name

        return None
    except Exception as e:
        print(f"Error parsing {filepath}: {e}")
        return None

def fix_init_file(category_path, category_name):
    """Fix the __init__.py file for a category."""
    init_file = os.path.join(category_path, '__init__.py')

    if not os.path.exists(init_file):
        print(f"No __init__.py found at {init_file}")
        return False

    # Read current __init__.py
    with open(init_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # Extract all import lines
    import_pattern = r'from \.(\w+) import (\w+)'
    imports = re.findall(import_pattern, content)

    fixed_imports = []
    all_list = []

    for module_name, imported_name in imports:
        module_file = os.path.join(category_path, f'{module_name}.py')

        if os.path.exists(module_file):
            actual_class_name = extract_class_name(module_file)

            if actual_class_name:
                fixed_imports.append((module_name, actual_class_name))
                all_list.append(actual_class_name)
                print(f"  {module_name}.py: {imported_name} -> {actual_class_name}")
            else:
                print(f"  WARNING: Could not find class name in {module_file}")
                fixed_imports.append((module_name, imported_name))
                all_list.append(imported_name)
        else:
            print(f"  WARNING: Module file not found: {module_file}")
            fixed_imports.append((module_name, imported_name))
            all_list.append(imported_name)

    # Generate new content
    new_content = content.split('from .')[0]  # Keep header

    # Add imports
    for module_name, class_name in fixed_imports:
        new_content += f"from .{module_name} import {class_name}\n"

    # Add __all__
    new_content += '\n__all__ = [\n'
    for class_name in all_list:
        new_content += f"    '{class_name}',\n"
    new_content += ']\n'

    # Write back
    with open(init_file, 'w', encoding='utf-8') as f:
        f.write(new_content)

    print(f"Fixed {init_file}")
    return True

def main():
    """Fix all indicator category __init__.py files."""
    indicators_base = 'DiscoveryEngine/indicators'

    categories = ['trend', 'momentum', 'volatility', 'volume', 'pilot']

    for category in categories:
        category_path = os.path.join(indicators_base, category)

        if os.path.exists(category_path):
            print(f"\n{'='*70}")
            print(f"Fixing {category.upper()} indicators")
            print(f"{'='*70}")
            fix_init_file(category_path, category)

    print(f"\n{'='*70}")
    print("All imports fixed!")
    print(f"{'='*70}")

if __name__ == '__main__':
    main()
