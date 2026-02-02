import sys
sys.path.insert(0, r'C:\Users\Administrator\AppData\Roaming\Python\Python311\site-packages')

from tree_sitter import Language
import inspect

print("Language class methods:")
for name in dir(Language):
    if not name.startswith('_'):
        print(f"  {name}")

print("\nChecking for build_library:")
print(f"  hasattr(Language, 'build_library'): {hasattr(Language, 'build_library')}")
print(f"  callable(getattr(Language, 'build_library', None)): {callable(getattr(Language, 'build_library', None))}")

# Check if it's a class method or static method
if hasattr(Language, 'build_library'):
    import inspect
    method = getattr(Language, 'build_library')
    print(f"  Type: {type(method)}")
    if isinstance(method, (classmethod, staticmethod)):
        print(f"  Is classmethod: {isinstance(method, classmethod)}")
        print(f"  Is staticmethod: {isinstance(method, staticmethod)}")
