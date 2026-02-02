import sys
sys.path.insert(0, r'C:\Users\Administrator\AppData\Roaming\Python\Python311\site-packages')

import tree_sitter
from tree_sitter import Language, Parser
print("✓ tree-sitter imported successfully")
print(f"Language class available: {Language is not None}")
print(f"Parser class available: {Parser is not None}")
