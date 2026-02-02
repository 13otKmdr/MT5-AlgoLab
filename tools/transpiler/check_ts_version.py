import sys
sys.path.insert(0, r'C:\Users\Administrator\AppData\Roaming\Python\Python311\site-packages')

import tree_sitter
print("Current tree-sitter version not directly accessible")
print("\nChecking API availability...")

# Try to import older API elements
try:
    from tree_sitter import Language, Parser
    print("✓ Language and Parser classes available")

    # Check for build_library in different places
    if hasattr(Language, 'build_library'):
        print("✓ Language.build_library exists")
    else:
        print("✗ Language.build_library does NOT exist")
        print("  This is tree-sitter 0.21+ which removed build_library")

    # Check module-level functions
    if hasattr(tree_sitter, 'build_library'):
        print("✓ tree_sitter.build_library exists (module-level)")
    else:
        print("✗ tree_sitter.build_library does NOT exist")

except Exception as e:
    print(f"✗ Error: {e}")
