# MT5 to Python Transpiler Tools

This directory contains tooling for semi-automated porting of MT5 (.mq5) indicators to Python.

## Directory Structure

```
tools/transpiler/
├── README.md                        # This file
└── tree-sitter-mql5/                # MQL5 parser (cloned from GitHub)
    ├── grammar.js                   # Grammar definition (extends tree-sitter-cpp)
    ├── src/                         # Compiled parser files
    │   ├── grammar.json            # Parser grammar (344KB)
    │   ├── parser.c                # Generated C parser
    │   └── scanner.cc              # Scanner implementation
    ├── examples/                   # Example MQL5 code snippets
    └── test/                       # Test fixtures
```

## Setup

The tree-sitter-mql5 parser is **NOT** available on PyPI and must be cloned from GitHub:

```bash
git clone https://github.com/mskelton/tree-sitter-mql5.git tools/transpiler/tree-sitter-mql5
```

### Prerequisites

- **Python 3.9+** with `tree-sitter` package: `pip install tree-sitter`
- **Node.js 18+** (for tree-sitter CLI, optional)
- **Optional**: Visual Studio (for building native bindings - not required for Python usage)

### Parser Location

The parser grammar is located at:
```
tools/transpiler/tree-sitter-mql5/src/grammar.json
```

This is a **pre-compiled** grammar file included in the repository. You do **NOT** need to build the native bindings for Python usage.

## Usage

### Python Integration

```python
from tree_sitter import Language, Parser

# Build the language from grammar
Language.build_library(
    'build/my-languages.so',
    ['tools/transpiler/tree-sitter-mql5']
)

# Load the language
MQL5 = Language('build/my-languages.so', 'mql5')

# Create parser
parser = Parser()
parser.set_language(MQL5)

# Parse MQL5 code
tree = parser.parse(bytes(source_code, "utf8"))
```

### CLI Usage (Optional)

For quick testing without Python:

```bash
cd tools/transpiler/tree-sitter-mql5
npx tree-sitter generate  # Regenerate parser (if grammar.js changes)
npx tree-sitter parse     # Parse MQL5 file and show AST
```

## Components

### tree-sitter-mql5

Extends tree-sitter-cpp to support MQL5-specific syntax:
- MQL5 input keyword (storage class specifier)
- MT5 indicator buffers
- OnInit, OnCalculate, OnTimer handlers
- Indicator properties (indicator_levelcolor, etc.)

### Future Components (To Be Implemented)

- `mq5_parser.py` - Parse MQL5 source files into AST
- `python_ast_generator.py` - Generate Python AST from MQL5 AST
- `transpile.py` - CLI tool for batch conversion

## Architecture

```
┌─────────────────┐
│   .mq5 Source   │
└────────┬────────┘
         │
         ▼
┌─────────────────────────┐
│  tree-sitter-mql5       │
│  (MQL5 Parser)          │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│  MQL5 AST               │
│  (CST nodes)            │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│  mq5_parser.py          │
│  (Python wrapper)       │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│  Python AST             │
│  (ast module)           │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│  .py Indicator Code     │
└─────────────────────────┘
```

## References

- **tree-sitter-mql5**: https://github.com/mskelton/tree-sitter-mql5
- **tree-sitter Python docs**: https://tree-sitter.github.io/tree-sitter/using-parsers#python
- **MQL5 Reference**: https://www.mql5.com/en/docs

## Notes

- The parser is an extension of tree-sitter-cpp, so it inherits all C++ grammar rules
- Native bindings compilation requires Visual Studio on Windows (not required for usage)
- Pre-compiled parser.c and grammar.json are included in the repository
- Test fixtures in `tree-sitter-mql5/test/` show expected parse trees
