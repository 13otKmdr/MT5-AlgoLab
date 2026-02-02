import sys
sys.path.insert(0, r'C:\Users\Administrator\AppData\Roaming\Python\Python311\site-packages')

from tree_sitter import Language

print("Checking tree-sitter 0.20.4 API...")
print(f"✓ Language imported")
print(f"✓ Language.build_library exists: {hasattr(Language, 'build_library')}")
print(f"✓ Callable: {callable(getattr(Language, 'build_library', None))}")
