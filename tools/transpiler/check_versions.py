import sys
sys.path.insert(0, r'C:\Users\Administrator\AppData\Roaming\Python\Python311\site-packages')

print("Checking installed versions:")

# Check tree-sitter
try:
    import tree_sitter
    print(f"  tree_sitter location: {tree_sitter.__file__}")
    # Check for version
    if hasattr(tree_sitter, '__version__'):
        print(f"  tree_sitter version: {tree_sitter.__version__}")
    else:
        print(f"  tree_sitter version (not directly available)")

    # Check Language class
    from tree_sitter import Language
    print(f"  Language class location: {Language.__module__}")
except Exception as e:
    print(f"  tree_sitter error: {e}")

# Check tree-sitter-languages
try:
    import tree_sitter_languages
    print(f"  tree_sitter_languages location: {tree_sitter_languages.__file__}")
except Exception as e:
    print(f"  tree_sitter_languages error: {e}")

print("\nTrying direct Language construction:")
from tree_sitter import Language
try:
    # Try creating a Language object (for testing)
    print(f"  Language class: {Language}")
    print(f"  Language.__init__: {Language.__init__}")
except Exception as e:
    print(f"  Error: {e}")
