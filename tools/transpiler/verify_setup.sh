#!/bin/bash
# Verification script for tree-sitter-mql5 setup

echo "=== Verifying tree-sitter-mql5 Setup ==="
echo ""

# Check if directory exists
if [ -d "tools/transpiler/tree-sitter-mql5" ]; then
    echo "✓ Directory exists: tools/transpiler/tree-sitter-mql5"
else
    echo "✗ Directory NOT found: tools/transpiler/tree-sitter-mql5"
    exit 1
fi

# Check if grammar.json exists (in src/ subdirectory)
if [ -f "tools/transpiler/tree-sitter-mql5/src/grammar.json" ]; then
    SIZE=$(du -h tools/transpiler/tree-sitter-mql5/src/grammar.json | cut -f1)
    echo "✓ Grammar file exists: tools/transpiler/tree-sitter-mql5/src/grammar.json ($SIZE)"
else
    echo "✗ Grammar file NOT found: tools/transpiler/tree-sitter-mql5/src/grammar.json"
    exit 1
fi

# Check if grammar.js exists
if [ -f "tools/transpiler/tree-sitter-mql5/grammar.js" ]; then
    echo "✓ Grammar definition exists: tools/transpiler/tree-sitter-mql5/grammar.js"
else
    echo "✗ Grammar definition NOT found: tools/transpiler/tree-sitter-mql5/grammar.js"
    exit 1
fi

# Check if parser.c exists (compiled parser)
if [ -f "tools/transpiler/tree-sitter-mql5/src/parser.c" ]; then
    echo "✓ Compiled parser exists: tools/transpiler/tree-sitter-mql5/src/parser.c"
else
    echo "✗ Compiled parser NOT found: tools/transpiler/tree-sitter-mql5/src/parser.c"
    exit 1
fi

echo ""
echo "=== Setup Verification Complete ==="
echo "All required files are present."
echo ""
echo "Note: Grammar file is located in src/ subdirectory (pre-compiled)."
echo "Path: tools/transpiler/tree-sitter-mql5/src/grammar.json"
