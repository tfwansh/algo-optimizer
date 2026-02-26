"""
code_io.py — Read, write, and format Python source code.

Provides utilities for loading source files, parsing them to AST,
unparsing back to source, and optional formatting.
"""

import ast
import textwrap
from pathlib import Path
from typing import Optional


def read_source(filepath: str) -> str:
    """Read Python source code from a file."""
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Source file not found: {filepath}")
    if not path.suffix == ".py":
        raise ValueError(f"Expected a .py file, got: {path.suffix}")
    return path.read_text(encoding="utf-8")


def parse_source(source: str) -> ast.Module:
    """Parse Python source string into an AST Module node."""
    try:
        return ast.parse(source)
    except SyntaxError as e:
        raise SyntaxError(f"Failed to parse Python source: {e}") from e


def unparse_ast(tree: ast.AST) -> str:
    """Convert an AST back to Python source code (Python 3.9+)."""
    return ast.unparse(tree)


def format_code(source: str) -> str:
    """
    Attempt to format Python source code using black.
    Falls back to raw source if black is not installed.
    """
    try:
        import black
        return black.format_str(source, mode=black.Mode())
    except ImportError:
        # black not installed — return as-is
        return source
    except Exception:
        # formatting failed — return as-is
        return source


def write_source(filepath: str, source: str, format_output: bool = True) -> None:
    """Write Python source code to a file, optionally formatting it."""
    if format_output:
        source = format_code(source)
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")


def extract_functions(tree: ast.Module) -> list[ast.FunctionDef]:
    """Extract all top-level function definitions from an AST."""
    return [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]


def get_function_source(source: str, func_name: str) -> Optional[str]:
    """Extract the source code of a specific function by name."""
    tree = parse_source(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == func_name:
            return ast.get_source_segment(source, node)
    return None
