import sys
sys.path.insert(0, r'C:\Users\Administrator\AppData\Roaming\Python\Python311\site-packages')

import tree_sitter_languages
import inspect

print("tree_sitter_languages attributes:")
for attr in dir(tree_sitter_languages):
    if not attr.startswith('_'):
        obj = getattr(tree_sitter_languages, attr)
        print(f"  {attr}: {type(obj)}")

print("\nChecking for get_language:")
print(f"  hasattr: {hasattr(tree_sitter_languages, 'get_language')}")

# Try different APIs
print("\nTrying different import methods:")
try:
    from tree_sitter_languages import get_language
    print("  ✓ from tree_sitter_languages import get_language")
except Exception as e:
    print(f"  ✗ from import failed: {e}")

try:
    lang = tree_sitter_languages.Language
    print(f"  ✓ tree_sitter_languages.Language: {lang}")
except Exception as e:
    print(f"  ✗ Language attribute: {e}")

# Check available languages
try:
    langs = tree_sitter_languages.get_languages()
    print(f"\n✓ Available languages: {langs[:5]}...")
except Exception as e:
    print(f"\n✗ get_languages() failed: {e}")
