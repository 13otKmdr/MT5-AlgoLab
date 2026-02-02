#!/usr/bin/env python
"""
Fix test file imports to match actual class names.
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
        print(f"Error parsing {filepath}: {e}")
        return None

def fix_test_file(test_file):
    """Fix imports in a test file."""
    try:
        with open(test_file, 'r', encoding='utf-8') as f:
            content = f.read()

        # Find all direct imports from indicator modules
        # Pattern: from DiscoveryEngine.indicators.category.module import Name
        import_pattern = r'from DiscoveryEngine\.indicators\.\w+\.(\w+) import (\w+)'

        imports = re.findall(import_pattern, content)

        if not imports:
            return False

        # Track replacements
        replacements = []

        for module_name, imported_name in imports:
            # Try to find the actual module file
            for category in ['trend', 'momentum', 'volatility', 'volume', 'pilot']:
                module_file = f'DiscoveryEngine/indicators/{category}/{module_name}.py'
                if os.path.exists(module_file):
                    actual_class_name = extract_class_name(module_file)
                    if actual_class_name and actual_class_name != imported_name:
                        replacements.append((imported_name, actual_class_name))
                        print(f"  {test_file}: {module_name}.{imported_name} -> {actual_class_name}")
                    break

        # Apply replacements
        for old_name, new_name in replacements:
            content = content.replace(f'from DiscoveryEngine.indicators', f'from DiscoveryEngine.indicators')
            content = re.sub(
                rf'from DiscoveryEngine\.indicators\.\w+\.\w+ import {old_name}',
                lambda m: m.group(0).replace(f'import {old_name}', f'import {new_name}'),
                content
            )
            # Also replace class names in test code
            content = re.sub(
                rf'\bclass Test{old_name}\b',
                f'class Test{new_name}',
                content
            )
            content = re.sub(
                rf'\b{old_name}\(',
                f'{new_name}(',
                content
            )

        # Write back
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write(content)

        return len(replacements) > 0

    except Exception as e:
        print(f"Error fixing {test_file}: {e}")
        return False

def main():
    """Fix all test files."""
    test_dirs = [
        'tests/indicators/trend',
        'tests/indicators/momentum',
        'tests/indicators/volatility',
        'tests/indicators/volume',
        'tests/indicators/pilot'
    ]

    for test_dir in test_dirs:
        if os.path.exists(test_dir):
            print(f"\n{'='*70}")
            print(f"Fixing tests in {test_dir}")
            print(f"{'='*70}")

            for filename in os.listdir(test_dir):
                if filename.startswith('test_') and filename.endswith('.py'):
                    test_file = os.path.join(test_dir, filename)
                    if fix_test_file(test_file):
                        print(f"  Fixed {filename}")

    print(f"\n{'='*70}")
    print("All test imports fixed!")
    print(f"{'='*70}")

if __name__ == '__main__':
    main()
