import sys
sys.path.insert(0, r'C:\Users\Administrator\AppData\Roaming\Python\Python311\site-packages')

import tree_sitter_languages
import inspect

print("Testing get_language signature:")
sig = inspect.signature(tree_sitter_languages.get_language)
print(f"  Signature: {sig}")

print("\nTrying get_language('cpp'):")
try:
    lang = tree_sitter_languages.get_language("cpp")
    print(f"  ✓ Success! Type: {type(lang)}")
    print(f"  Language object: {lang}")
except Exception as e:
    print(f"  ✗ Failed: {e}")

print("\nTrying get_parser('cpp'):")
try:
    parser = tree_sitter_languages.get_parser("cpp")
    print(f"  ✓ Success! Type: {type(parser)}")
except Exception as e:
    print(f"  ✗ Failed: {e}")
