"""
MQ5 AST Parser

Parses MT5 (.mq5) indicator files using tree-sitter-mql5 grammar.

This module provides a Python wrapper around the tree-sitter parser
to extract structured information from MQL5 source code.

Note: Uses tree-sitter-languages package which provides pre-built language
libraries. If not available, falls back to CPP parser (MQL5 is C++ based).

Example:
    >>> from tools.transpiler.mq5_parser import MQ5Parser
    >>> parser = MQ5Parser()
    >>> result = parser.parse_file('path/to/indicator.mq5')
    >>> print(result.indicator_name)
    >>> print(result.input_parameters)
"""

import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field

# Add user site-packages to path for tree-sitter import
# (Required when installed with --user flag due to permission issues)
user_site = r'C:\Users\Administrator\AppData\Roaming\Python\Python311\site-packages'
if user_site not in sys.path:
    sys.path.insert(0, user_site)

from tree_sitter import Language, Parser, Node

# Try to use tree-sitter-languages for pre-built language support
try:
    import tree_sitter_languages
    HAS_PREBUILT_LANGUAGES = True
except ImportError:
    HAS_PREBUILT_LANGUAGES = False


@dataclass
class IndicatorMetadata:
    """Metadata extracted from MQL5 indicator source code."""

    indicator_name: str = ""
    description: List[str] = field(default_factory=list)
    version: str = ""
    copyright: str = ""
    link: str = ""
    properties: Dict[str, str] = field(default_factory=dict)

    def __str__(self) -> str:
        return f"IndicatorMetadata(name={self.indicator_name}, version={self.version})"


@dataclass
class InputParameter:
    """Input parameter definition from MQL5 indicator."""

    name: str = ""
    type: str = ""
    default_value: str = ""
    comment: str = ""
    group: str = ""

    def __str__(self) -> str:
        return f"InputParameter({self.type} {self.name} = {self.default_value})"


@dataclass
class BufferDeclaration:
    """Indicator buffer declaration."""

    name: str = ""
    type: str = "double"
    is_plot_buffer: bool = False
    index: Optional[int] = None

    def __str__(self) -> str:
        kind = "plot" if self.is_plot_buffer else "calc"
        return f"Buffer({self.name}: {kind}, index={self.index})"


@dataclass
class FunctionInfo:
    """Function definition information."""

    name: str = ""
    return_type: str = ""
    parameters: List[str] = field(default_factory=list)
    body_text: str = ""
    is_handler: bool = False  # OnInit, OnCalculate, OnTimer, etc.

    def __str__(self) -> str:
        return f"FunctionInfo({self.return_type} {self.name}({', '.join(self.parameters)}))"


@dataclass
class MQ5ParseResult:
    """Complete parse result for an MQL5 indicator file."""

    file_path: str = ""
    source_code: str = ""
    metadata: IndicatorMetadata = field(default_factory=IndicatorMetadata)
    input_parameters: List[InputParameter] = field(default_factory=list)
    buffers: List[BufferDeclaration] = field(default_factory=list)
    functions: List[FunctionInfo] = field(default_factory=list)
    enums: List[str] = field(default_factory=list)
    global_variables: List[str] = field(default_factory=list)

    # AST root node for advanced queries
    ast_root: Optional[Node] = None
    language_used: str = ""  # Track which parser was used (cpp, mql5, etc.)

    def __str__(self) -> str:
        return (
            f"MQ5ParseResult(\n"
            f"  file={self.file_path},\n"
            f"  parser={self.language_used},\n"
            f"  name={self.metadata.indicator_name},\n"
            f"  parameters={len(self.input_parameters)},\n"
            f"  buffers={len(self.buffers)},\n"
            f"  functions={len(self.functions)}\n"
            f")"
        )


class MQ5Parser:
    """
    Parser for MT5 (.mq5) indicator files using tree-sitter.

    This class provides methods to parse MQL5 source code and extract
    structured information about indicators, including parameters,
    buffers, functions, and metadata.

    Uses tree-sitter-languages package for pre-built language support.
    Falls back to CPP parser if MQL5 is not available.

    Attributes:
        language: Tree-sitter Language object for parsing
        parser: Tree-sitter Parser instance

    Example:
        >>> parser = MQ5Parser()
        >>> result = parser.parse_file('ALMA.mq5')
        >>> print(result.metadata.indicator_name)
        'ALMA'
    """

    def __init__(self, use_mql5: bool = False):
        """
        Initialize the MQ5 parser.

        Args:
            use_mql5: If True, attempt to use tree-sitter-mql5 grammar.
                     Requires C compiler for compilation. Default is False
                     (uses pre-built cpp parser from tree-sitter-languages).

        Raises:
            Exception: If no suitable language parser can be loaded
        """
        self.parser = None
        self.language = None
        self.language_name = ""
        self._use_fallback = False  # Track if using regex fallback

        # Try to use tree-sitter-languages (preferred - no compilation needed)
        if HAS_PREBUILT_LANGUAGES and not use_mql5:
            try:
                # MQL5 is based on C++, so use CPP parser
                # This handles most MQL5 syntax correctly
                self.parser = Parser()
                self.language = tree_sitter_languages.get_language("cpp")
                self.parser.set_language(self.language)
                self.language_name = "cpp"
                return
            except Exception as e:
                print(f"Warning: Could not load CPP from tree-sitter-languages: {e}")
                print("Falling back to basic regex-based parser...")

        # Fallback to basic regex parser
        self._use_fallback = True
        self.language_name = "regex"

    def _build_language_from_source(self, grammar_path: Path) -> None:
        """
        Build tree-sitter language from grammar source.

        Requires a C compiler (gcc, clang, or MSVC) to be installed.
        """
        build_dir = Path(__file__).parent / "build"
        build_dir.mkdir(exist_ok=True)
        library_path = build_dir / "mql5_languages.so"

        if not library_path.exists():
            # This requires tree-sitter 0.20.x with build_library support
            try:
                Language.build_library(
                    str(library_path),
                    [str(grammar_path)]
                )
            except AttributeError:
                raise Exception(
                    "Language.build_library not available. "
                    "Install tree-sitter==0.20.4 or use tree-sitter-languages package."
                )
            except Exception as e:
                raise Exception(
                    f"Failed to build language library: {e}\n"
                    f"Install Visual Studio Build Tools or use: pip install tree-sitter-languages"
                ) from e

        self.language = Language(str(library_path), "mql5")
        self.language_name = "mql5"
        self.parser.set_language(self.language)

    def parse_file(self, file_path: str) -> MQ5ParseResult:
        """
        Parse an MQL5 indicator file.

        Args:
            file_path: Path to .mq5 file

        Returns:
            MQ5ParseResult containing extracted information

        Raises:
            FileNotFoundError: If file does not exist
            Exception: If parsing fails
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Read source code - try encodings in order, validate content looks like code
        source_code = None
        for encoding in ['utf-8', 'utf-16-le', 'utf-16', 'latin-1']:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    test_content = f.read(1000)  # Read first 1000 chars to validate
                    f.seek(0)  # Reset to start

                    # Validate content looks like MQL5 code (has comments, properties, etc.)
                    # MQL5 files should have these patterns
                    if '//' in test_content or '#property' in test_content or 'input' in test_content:
                        source_code = f.read()
                        break
            except (UnicodeDecodeError, UnicodeError):
                continue

        if source_code is None:
            # Last resort: read with errors='ignore'
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                source_code = f.read()

        # Parse source code
        return self.parse_source(source_code, str(file_path))

    def parse_source(self, source_code: str, file_path: str = "") -> MQ5ParseResult:
        """
        Parse MQL5 source code string.

        Args:
            source_code: MQL5 source code
            file_path: Optional file path for error reporting

        Returns:
            MQ5ParseResult containing extracted information

        Raises:
            Exception: If parsing fails
        """
        if self._use_fallback:
            # Use regex-based fallback parser
            return self._parse_with_regex(source_code, file_path)

        # Parse to AST
        tree = self.parser.parse(bytes(source_code, "utf8"))
        root_node = tree.root_node

        # Check for syntax errors
        if root_node.has_error:
            # Find first error node
            error_node = self._find_error_node(root_node)
            if error_node:
                line, col = error_node.start_point
                raise Exception(
                    f"Syntax error in {file_path or 'source'} at line {line + 1}, col {col + 1}\n"
                    f"Node type: {error_node.type}"
                )

        # Extract information
        result = MQ5ParseResult(
            file_path=file_path,
            source_code=source_code,
            ast_root=root_node,
            language_used=self.language_name
        )

        # Extract metadata
        result.metadata = self._extract_metadata(root_node, source_code)

        # Extract input parameters
        result.input_parameters = self._extract_input_parameters(root_node, source_code)

        # Extract buffers
        result.buffers = self._extract_buffers(root_node, source_code)

        # Extract functions
        result.functions = self._extract_functions(root_node, source_code)

        # Extract enums
        result.enums = self._extract_enums(root_node, source_code)

        # Extract global variables
        result.global_variables = self._extract_global_variables(root_node, source_code)

        return result

    def _parse_with_regex(self, source_code: str, file_path: str) -> MQ5ParseResult:
        """
        Fallback parser using regex when tree-sitter is unavailable.

        This is a basic parser that extracts common MQL5 structures using regex patterns.
        It's less accurate than tree-sitter but provides basic functionality.
        """
        import re

        result = MQ5ParseResult(
            file_path=file_path,
            source_code=source_code,
            language_used="regex"
        )

        # Extract metadata from #property directives
        metadata = IndicatorMetadata()

        # Copyright
        copyright_match = re.search(r'#property\s+copyright\s+"([^"]+)"', source_code)
        if copyright_match:
            metadata.copyright = copyright_match.group(1)

        # Version
        version_match = re.search(r'#property\s+version\s+"([^"]+)"', source_code)
        if version_match:
            metadata.version = version_match.group(1)

        # Description (can be multiple)
        desc_matches = re.findall(r'#property\s+description\s+"([^"]+)"', source_code)
        metadata.description = desc_matches

        # Link
        link_match = re.search(r'#property\s+link\s+"([^"]+)"', source_code)
        if link_match:
            metadata.link = link_match.group(1)

        # Try to extract indicator name from OnInit
        init_match = re.search(r'IndicatorSetString\s*\(\s*INDICATOR_SHORTNAME[^,]*,\s*"([^"]+)"', source_code)
        if init_match:
            raw_name = init_match.group(1)
            # Clean up: Remove trailing parentheses, quotes, and special characters
            # MQL5 sources often have names like "Momentum(" which we need to clean
            metadata.indicator_name = raw_name.rstrip('(').strip().strip('"')

        result.metadata = metadata

        # Extract input parameters
        # Improved pattern to avoid matching across multiple lines
        # Matches: input type name = default; // optional comment
        param_pattern = r'input\s+(\w+(?:\s*<[^>]+>)?)\s+(\w+)\s*=\s*([^;\n\r]+);'
        for match in re.finditer(param_pattern, source_code):
            param = InputParameter()
            param.type = match.group(1).strip()
            param.name = match.group(2).strip()
            default_val = match.group(3).strip()
            # Remove any trailing comments (// ...) from default value
            if '//' in default_val:
                default_val = default_val.split('//')[0].strip()
            param.default_value = default_val
            result.input_parameters.append(param)

        # Extract buffer declarations (arrays)
        buffer_pattern = r'double\s+(\w+\[\])\s*;'
        for match in re.finditer(buffer_pattern, source_code):
            buf = BufferDeclaration()
            buf.name = match.group(1).replace("[]", "").strip()
            buf.type = "double"
            result.buffers.append(buf)

        # Extract functions
        func_pattern = r'(?:int|void|double|bool|string)\s+(\w+)\s*\(([^)]*)\)\s*\{'
        for match in re.finditer(func_pattern, source_code):
            func = FunctionInfo()
            func.name = match.group(1)
            func.parameters = [p.strip() for p in match.group(2).split(',') if p.strip()]
            func.is_handler = func.name in ["OnInit", "OnCalculate", "OnTimer", "OnDeinit"]
            result.functions.append(func)

        # Extract enums
        enum_pattern = r'enum\s+\w+\s*\{[^}]+\}'
        for match in re.finditer(enum_pattern, source_code, re.MULTILINE | re.DOTALL):
            result.enums.append(match.group(0).strip())

        # Extract global variables (simple declarations)
        var_pattern = r'^(?:int|double|bool|string)\s+(\w+)\s*;'
        for match in re.finditer(var_pattern, source_code, re.MULTILINE):
            result.global_variables.append(match.group(0).strip())

        return result

    def _find_error_node(self, node: Node) -> Optional[Node]:
        """Recursively find first error node in tree."""
        if node.is_error or node.is_missing:
            return node
        for child in node.children:
            if error := self._find_error_node(child):
                return error
        return None

    def _extract_metadata(self, root: Node, source: str) -> IndicatorMetadata:
        """Extract indicator metadata (properties, copyright, etc.)."""
        metadata = IndicatorMetadata()

        # Traverse AST looking for property declarations and comments
        self._traverse_ast(root, source, {
            "preproc_def": self._extract_property_directive,
            "comment": self._extract_comment_metadata,
        }, metadata)

        # Try to extract indicator name from short_name property or file
        if not metadata.indicator_name:
            # Look for IndicatorSetString(INDICATOR_SHORTNAME, ...)
            for func in self._extract_functions(root, source):
                if func.name == "OnInit" and "short_name" in func.body_text.lower():
                    # Extract from body
                    if "IndicatorSetString" in func.body_text:
                        import re
                        match = re.search(r'IndicatorSetString\s*\(\s*INDICATOR_SHORTNAME\s*,\s*"([^"]+)"', func.body_text)
                        if match:
                            metadata.indicator_name = match.group(1)
                            break

        return metadata

    def _extract_property_directive(self, node: Node, source: str, metadata: IndicatorMetadata) -> None:
        """Extract #property directives."""
        # Extract property name and value
        for child in node.children:
            if child.type == "identifier":
                prop_name = source[child.start_byte:child.end_byte]
                if prop_name == "property":
                    # Get property arguments
                    prop_text = source[node.start_byte:node.end_byte]
                    if '"copyright"' in prop_text:
                        # Extract copyright string
                        start = prop_text.find('"copyright"') + len('"copyright"')
                        start = prop_text.find('"', start) + 1
                        end = prop_text.find('"', start)
                        metadata.copyright = prop_text[start:end]
                    elif '"version"' in prop_text:
                        # Extract version string
                        start = prop_text.find('"version"') + len('"version"')
                        start = prop_text.find('"', start) + 1
                        end = prop_text.find('"', start)
                        metadata.version = prop_text[start:end]
                    elif '"description"' in prop_text:
                        # Extract description
                        start = prop_text.find('"description"') + len('"description"')
                        start = prop_text.find('"', start) + 1
                        end = prop_text.find('"', start)
                        desc = prop_text[start:end]
                        metadata.description.append(desc)

    def _extract_comment_metadata(self, node: Node, source: str, metadata: IndicatorMetadata) -> None:
        """Extract metadata from header comments."""
        comment_text = source[node.start_byte:node.end_byte]
        # Could extract additional info from structured comments
        pass

    def _extract_input_parameters(self, root: Node, source: str) -> List[InputParameter]:
        """Extract input parameter declarations."""
        parameters = []

        self._traverse_ast(root, source, {
            "declaration": self._extract_input_declaration,
        }, parameters)

        return parameters

    def _extract_input_declaration(self, node: Node, source: str, params: List[InputParameter]) -> None:
        """Extract input parameter from declaration node."""
        # Check if this is an 'input' declaration
        for child in node.children:
            if child.type == "storage_class_specifier":
                specifier = source[child.start_byte:child.end_byte]
                if "input" in specifier.lower():
                    # Extract parameter info
                    param = InputParameter()
                    param.name = self._extract_identifier(node, source)
                    param.type = self._extract_type(node, source)
                    param.default_value = self._extract_initializer(node, source)
                    params.append(param)
                    break

    def _extract_buffers(self, root: Node, source: str) -> List[BufferDeclaration]:
        """Extract indicator buffer declarations."""
        buffers = []

        # Look for array declarations with [] suffix
        self._traverse_ast(root, source, {
            "declaration": lambda n, s, b: self._extract_buffer_declaration(n, s, b),
        }, buffers)

        return buffers

    def _extract_buffer_declaration(self, node: Node, source: str, buffers: List[BufferDeclaration]) -> None:
        """Extract buffer from array declaration."""
        # Check if declaration name ends with []
        decl_text = source[node.start_byte:node.end_byte]

        # Extract buffer name
        name = self._extract_identifier(node, source)
        if name and "[]" in decl_text[:decl_text.find(name) + len(name) + 10]:
            buffer_decl = BufferDeclaration()
            buffer_decl.name = name.replace("[]", "").strip()
            buffer_decl.type = self._extract_type(node, source) or "double"
            buffers.append(buffer_decl)

    def _extract_functions(self, root: Node, source: str) -> List[FunctionInfo]:
        """Extract function definitions."""
        functions = []

        self._traverse_ast(root, source, {
            "function_definition": self._extract_function_definition,
        }, functions)

        return functions

    def _extract_function_definition(self, node: Node, source: str, functions: List[FunctionInfo]) -> None:
        """Extract function info from function definition node."""
        func_info = FunctionInfo()

        # Extract return type
        type_node = node.child_by_field_name("type")
        if type_node:
            func_info.return_type = source[type_node.start_byte:type_node.end_byte]

        # Extract function name
        declarator = node.child_by_field_name("declarator")
        if declarator:
            func_info.name = self._extract_identifier(declarator, source)

        # Check if this is a handler function
        if func_info.name in ["OnInit", "OnCalculate", "OnTimer", "OnDeinit"]:
            func_info.is_handler = True

        # Extract parameters
        params_node = declarator.child_by_field_name("parameters") if declarator else None
        if params_node:
            func_info.parameters = self._extract_parameter_list(params_node, source)

        # Extract body text
        body_node = node.child_by_field_name("body")
        if body_node:
            func_info.body_text = source[body_node.start_byte:body_node.end_byte]

        functions.append(func_info)

    def _extract_enums(self, root: Node, source: str) -> List[str]:
        """Extract enum definitions."""
        enums = []

        self._traverse_ast(root, source, {
            "enum_specifier": lambda n, s, e: e.append(source[n.start_byte:n.end_byte]),
        }, enums)

        return enums

    def _extract_global_variables(self, root: Node, source: str) -> List[str]:
        """Extract global variable declarations."""
        variables = []

        self._traverse_ast(root, source, {
            "declaration": lambda n, s, v: self._maybe_add_global_var(n, s, v),
        }, variables)

        return variables

    def _maybe_add_global_var(self, node: Node, source: str, vars: List[str]) -> None:
        """Add declaration if it's a global variable (not input, not in function)."""
        decl_text = source[node.start_byte:node.end_byte]

        # Skip if it's an input parameter
        if "input" in decl_text.split()[0:3]:
            return

        # Skip if it's inside a function (check parent context)
        # For now, just add non-input declarations
        if "=" in decl_text or ";" in decl_text:
            vars.append(decl_text.strip())

    def _traverse_ast(self, node: Node, source: str, handlers: dict, context: Any) -> None:
        """
        Traverse AST and call handlers for specific node types.

        Args:
            node: AST node to start traversal from
            source: Source code string
            handlers: Dict mapping node types to handler functions
            context: Context object passed to handlers
        """
        handler = handlers.get(node.type)
        if handler:
            handler(node, source, context)

        # Recurse into children
        for child in node.children:
            self._traverse_ast(child, source, handlers, context)

    def _extract_identifier(self, node: Node, source: str) -> str:
        """Extract identifier from a node."""
        # Find identifier child
        for child in node.children:
            if child.type == "identifier":
                return source[child.start_byte:child.end_byte]

            # Check function declarator
            if child.type == "function_declarator":
                return self._extract_identifier(child, source)

            # Check array declarator
            if child.type == "array_declarator":
                return self._extract_identifier(child, source)

        return ""

    def _extract_type(self, node: Node, source: str) -> str:
        """Extract type from declaration node."""
        type_node = node.child_by_field_name("type")
        if type_node:
            return source[type_node.start_byte:type_node.end_byte]
        return ""

    def _extract_initializer(self, node: Node, source: str) -> str:
        """Extract initializer value from declaration."""
        init_node = node.child_by_field_name("value")
        if init_node:
            return source[init_node.start_byte:init_node.end_byte]
        return ""

    def _extract_parameter_list(self, params_node: Node, source: str) -> List[str]:
        """Extract parameter list from parameter list node."""
        params = []

        for child in params_node.children:
            if child.type == "parameter_declaration":
                param_text = source[child.start_byte:child.end_byte]
                params.append(param_text.strip())

        return params


def main():
    """CLI entry point for testing the parser."""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python mq5_parser.py <path-to-mq5-file>")
        print("\nExample:")
        print("  python mq5_parser.py MT5/Indicators/StonehillFOREX/UntestedMT5/Baseline/ALMA/ALMA.mq5")
        sys.exit(1)

    file_path = sys.argv[1]

    try:
        parser = MQ5Parser()
        result = parser.parse_file(file_path)

        print(f"✓ Successfully parsed {file_path}")
        print(f"\n{result}")
        print(f"\nMetadata: {result.metadata}")
        print(f"\nInput Parameters ({len(result.input_parameters)}):")
        for param in result.input_parameters:
            print(f"  {param}")

        print(f"\nBuffers ({len(result.buffers)}):")
        for buf in result.buffers:
            print(f"  {buf}")

        print(f"\nFunctions ({len(result.functions)}):")
        for func in result.functions:
            handler_marker = " [HANDLER]" if func.is_handler else ""
            print(f"  {func}{handler_marker}")

        print("\n✓ Parsing complete")

    except FileNotFoundError as e:
        print(f"✗ Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"✗ Parse error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
