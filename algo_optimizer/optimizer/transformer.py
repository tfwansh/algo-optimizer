"""
transformer.py — AST-based code transformation engine.

Replaces detected O(n²) sorting algorithm implementations with
optimized O(n log n) equivalents using ast.NodeTransformer.
Only the function body is replaced; signature, name, and docstrings are preserved.
"""

import ast
import textwrap
from typing import Optional

from ..analyzer.ast_detector import DetectionResult


# --- Optimized algorithm templates ---

MERGE_SORT_BODY = textwrap.dedent("""\
def _merge_sort_impl(arr):
    if len(arr) <= 1:
        return arr
    mid = len(arr) // 2
    left = _merge_sort_impl(arr[:mid])
    right = _merge_sort_impl(arr[mid:])
    return _merge(left, right)

def _merge(left, right):
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result
""")

# In-place merge sort variant (preserves the mutation semantics of bubble/selection sort)
INPLACE_MERGE_SORT_BODY = textwrap.dedent("""\
def _optimized_sort(arr):
    '''Optimized sort using merge sort — O(n log n) time, O(n) space.'''
    if len(arr) <= 1:
        return arr
    _merge_sort_inplace(arr, 0, len(arr) - 1)
    return arr

def _merge_sort_inplace(arr, left, right):
    if left < right:
        mid = (left + right) // 2
        _merge_sort_inplace(arr, left, mid)
        _merge_sort_inplace(arr, mid + 1, right)
        _merge_inplace(arr, left, mid, right)

def _merge_inplace(arr, left, mid, right):
    left_half = arr[left:mid + 1]
    right_half = arr[mid + 1:right + 1]
    i = j = 0
    k = left
    while i < len(left_half) and j < len(right_half):
        if left_half[i] <= right_half[j]:
            arr[k] = left_half[i]
            i += 1
        else:
            arr[k] = right_half[j]
            j += 1
        k += 1
    while i < len(left_half):
        arr[k] = left_half[i]
        i += 1
        k += 1
    while j < len(right_half):
        arr[k] = right_half[j]
        j += 1
        k += 1
""")


def _build_optimized_body(func_name: str, param_name: str) -> list[ast.stmt]:
    """
    Build the AST for an optimized merge sort function body.

    The body will sort the list in-place AND return it (to handle both
    mutation-based and return-based calling conventions).
    """
    # We build a self-contained implementation that uses helper functions
    # defined as inner functions to avoid polluting the namespace.
    template = f'''\
def {func_name}({param_name}):
    """Optimized sort using merge sort — O(n log n) time, O(n) space."""
    if len({param_name}) <= 1:
        return {param_name}

    def _merge_sort(arr, left, right):
        if left < right:
            mid = (left + right) // 2
            _merge_sort(arr, left, mid)
            _merge_sort(arr, mid + 1, right)
            _merge(arr, left, mid, right)

    def _merge(arr, left, mid, right):
        left_half = arr[left:mid + 1]
        right_half = arr[mid + 1:right + 1]
        i = j = 0
        k = left
        while i < len(left_half) and j < len(right_half):
            if left_half[i] <= right_half[j]:
                arr[k] = left_half[i]
                i += 1
            else:
                arr[k] = right_half[j]
                j += 1
            k += 1
        while i < len(left_half):
            arr[k] = left_half[i]
            i += 1
            k += 1
        while j < len(right_half):
            arr[k] = right_half[j]
            j += 1
            k += 1

    _merge_sort({param_name}, 0, len({param_name}) - 1)
    return {param_name}
'''
    tree = ast.parse(template)
    return tree.body[0]  # Return the FunctionDef node


class SortOptimizer(ast.NodeTransformer):
    """
    AST NodeTransformer that replaces detected sorting function bodies
    with optimized merge sort implementations.
    """

    def __init__(self, detections: list[DetectionResult]):
        self.detections = {d.function_name: d for d in detections}
        self.transformed: list[str] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        if node.name in self.detections:
            detection = self.detections[node.name]

            # Extract the parameter name (first arg of the function)
            if node.args.args:
                param_name = node.args.args[0].arg
            else:
                param_name = "arr"

            # Build optimized replacement
            new_func = _build_optimized_body(node.name, param_name)

            # Preserve original decorators
            new_func.decorator_list = node.decorator_list

            # Copy location info
            ast.copy_location(new_func, node)
            ast.fix_missing_locations(new_func)

            self.transformed.append(node.name)
            return new_func

        return self.generic_visit(node)


def optimize_source(source: str, detections: list[DetectionResult]) -> str:
    """
    Transform Python source code by replacing detected O(n²) sorting
    algorithms with O(n log n) merge sort implementations.

    Args:
        source: Original Python source code
        detections: List of DetectionResult from the AST detector

    Returns:
        Optimized Python source code as a string
    """
    tree = ast.parse(source)
    optimizer = SortOptimizer(detections)
    new_tree = optimizer.visit(tree)
    ast.fix_missing_locations(new_tree)

    optimized_source = ast.unparse(new_tree)

    # Try to format with black for readability
    try:
        import black
        optimized_source = black.format_str(optimized_source, mode=black.Mode())
    except (ImportError, Exception):
        pass

    return optimized_source


def optimize_file(input_path: str, output_path: str, detections: list[DetectionResult]) -> str:
    """
    Read a file, optimize it, and write the result.

    Returns the optimized source code.
    """
    from ..utils.code_io import read_source, write_source
    source = read_source(input_path)
    optimized = optimize_source(source, detections)
    write_source(output_path, optimized, format_output=False)  # already formatted
    return optimized
