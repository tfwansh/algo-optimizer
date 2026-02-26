"""
ast_detector.py — AST-based algorithm pattern detection.

Uses Python's ast.NodeVisitor to walk the AST and fingerprint
common O(n²) sorting algorithm patterns:
  - Bubble Sort: nested loops + adjacent-element swap
  - Selection Sort: nested loops + min-finding + single swap
  - Insertion Sort: outer for + inner while shifting + insertion
"""

import ast
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class DetectionResult:
    """Result of algorithm detection on a function."""
    function_name: str
    algorithm_name: str          # e.g. "bubble_sort", "selection_sort", "insertion_sort"
    confidence: float            # 0.0 to 1.0
    time_complexity: str         # e.g. "O(n²)"
    space_complexity: str        # e.g. "O(1)"
    node: ast.FunctionDef = field(repr=False)  # the matched AST node
    details: dict = field(default_factory=dict)


class _LoopAnalyzer(ast.NodeVisitor):
    """Analyze loop nesting, comparisons, and assignments in a function body."""

    def __init__(self):
        self.nested_for_depth = 0
        self.max_for_depth = 0
        self.has_while = False
        self.while_nodes: list[ast.While] = []
        self.for_nodes: list[ast.For] = []
        self.swaps: list[ast.Assign] = []
        self.comparisons: list[ast.Compare] = []
        self.augmented_assigns: list[ast.AugAssign] = []
        self._for_depth = 0

    def visit_For(self, node: ast.For):
        self._for_depth += 1
        self.max_for_depth = max(self.max_for_depth, self._for_depth)
        self.for_nodes.append(node)
        self.generic_visit(node)
        self._for_depth -= 1

    def visit_While(self, node: ast.While):
        self.has_while = True
        self.while_nodes.append(node)
        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign):
        # Detect tuple-swap pattern: a, b = b, a  or  arr[i], arr[j] = arr[j], arr[i]
        if (isinstance(node.value, ast.Tuple) and
            len(node.targets) == 1 and
            isinstance(node.targets[0], ast.Tuple)):
            target_tuple = node.targets[0]
            value_tuple = node.value
            if len(target_tuple.elts) == 2 and len(value_tuple.elts) == 2:
                self.swaps.append(node)
        self.generic_visit(node)

    def visit_Compare(self, node: ast.Compare):
        self.comparisons.append(node)
        self.generic_visit(node)

    def visit_AugAssign(self, node: ast.AugAssign):
        self.augmented_assigns.append(node)
        self.generic_visit(node)


def _has_adjacent_index_access(node: ast.AST) -> bool:
    """Check if there are subscript accesses like arr[j] and arr[j+1] or arr[j-1]."""
    subscripts = []
    for child in ast.walk(node):
        if isinstance(child, ast.Subscript):
            subscripts.append(child)

    # Look for pairs that differ by 1 (j vs j+1, or j vs j-1)
    for i, s1 in enumerate(subscripts):
        for s2 in subscripts[i+1:]:
            if _indices_differ_by_one(s1.slice, s2.slice):
                return True
    return False


def _indices_differ_by_one(slice1, slice2) -> bool:
    """Check if two index expressions differ by exactly 1 (e.g., j and j+1)."""
    # Case: slice1 = Name(j), slice2 = BinOp(j + 1)  or vice versa
    if isinstance(slice1, ast.Name) and isinstance(slice2, ast.BinOp):
        if (isinstance(slice2.op, ast.Add) and
            isinstance(slice2.left, ast.Name) and
            slice2.left.id == slice1.id and
            isinstance(slice2.right, ast.Constant) and
            slice2.right.value == 1):
            return True
    if isinstance(slice2, ast.Name) and isinstance(slice1, ast.BinOp):
        if (isinstance(slice1.op, ast.Add) and
            isinstance(slice1.left, ast.Name) and
            slice1.left.id == slice2.id and
            isinstance(slice1.right, ast.Constant) and
            slice1.right.value == 1):
            return True
    # Case: slice1 = BinOp(j - 1), slice2 = Name(j) or vice versa
    if isinstance(slice1, ast.Name) and isinstance(slice2, ast.BinOp):
        if (isinstance(slice2.op, ast.Sub) and
            isinstance(slice2.left, ast.Name) and
            slice2.left.id == slice1.id and
            isinstance(slice2.right, ast.Constant) and
            slice2.right.value == 1):
            return True
    if isinstance(slice2, ast.Name) and isinstance(slice1, ast.BinOp):
        if (isinstance(slice1.op, ast.Sub) and
            isinstance(slice1.left, ast.Name) and
            slice1.left.id == slice2.id and
            isinstance(slice1.right, ast.Constant) and
            slice1.right.value == 1):
            return True
    return False


def _count_nested_for_containing_swap(node: ast.AST) -> int:
    """Count how many nested For loops contain a swap statement."""
    count = 0
    for child in ast.walk(node):
        if isinstance(child, ast.For):
            for inner in ast.walk(child):
                if isinstance(inner, ast.For):
                    # Check if the inner for contains a swap
                    analyzer = _LoopAnalyzer()
                    analyzer.visit(inner)
                    if analyzer.swaps:
                        count += 1
    return count


def _detect_bubble_sort(func_node: ast.FunctionDef) -> Optional[DetectionResult]:
    """
    Detect Bubble Sort pattern:
    - Two nested for/while loops
    - Comparison of adjacent elements (arr[j] vs arr[j+1])
    - Swap of adjacent elements
    """
    analyzer = _LoopAnalyzer()
    analyzer.visit(func_node)

    # Must have nested loops (depth >= 2)
    has_nested = analyzer.max_for_depth >= 2 or (len(analyzer.for_nodes) >= 1 and analyzer.has_while)

    if not has_nested:
        return None

    # Must have at least one swap
    if not analyzer.swaps:
        return None

    # Check for adjacent-index access patterns in the function body
    has_adjacent = _has_adjacent_index_access(func_node)

    if not has_adjacent:
        return None

    # Confidence scoring
    confidence = 0.5
    if analyzer.max_for_depth >= 2:
        confidence += 0.2
    if len(analyzer.swaps) >= 1:
        confidence += 0.15
    if has_adjacent:
        confidence += 0.15

    return DetectionResult(
        function_name=func_node.name,
        algorithm_name="bubble_sort",
        confidence=min(confidence, 1.0),
        time_complexity="O(n²)",
        space_complexity="O(1)",
        node=func_node,
        details={
            "nested_depth": analyzer.max_for_depth,
            "swap_count": len(analyzer.swaps),
            "has_adjacent_access": has_adjacent,
        }
    )


def _detect_selection_sort(func_node: ast.FunctionDef) -> Optional[DetectionResult]:
    """
    Detect Selection Sort pattern:
    - Outer for loop
    - Inner for loop finding min/max index
    - Single swap AFTER the inner loop (not inside it)
    - Assignment like min_idx = i pattern
    """
    analyzer = _LoopAnalyzer()
    analyzer.visit(func_node)

    if analyzer.max_for_depth < 2:
        return None

    # Look for min_idx / min_index / minimum pattern in variable names
    has_min_var = False
    for node in ast.walk(func_node):
        if isinstance(node, ast.Name) and any(
            kw in node.id.lower() for kw in ("min", "max", "smallest", "largest", "idx")
        ):
            has_min_var = True
            break

    # Must have at least one swap
    has_swap = len(analyzer.swaps) >= 1

    if not has_swap:
        return None

    # Selection sort swaps are typically OUTSIDE the inner loop
    # Check if swap is at the same level as the outer for, not inside inner for
    # The key differentiator from bubble sort: NO adjacent-element comparison
    has_adjacent = _has_adjacent_index_access(func_node)

    # If it has adjacent access, it's more likely bubble sort
    if has_adjacent and not has_min_var:
        return None

    confidence = 0.4
    if has_min_var:
        confidence += 0.3
    if has_swap:
        confidence += 0.15
    if analyzer.max_for_depth >= 2:
        confidence += 0.15

    return DetectionResult(
        function_name=func_node.name,
        algorithm_name="selection_sort",
        confidence=min(confidence, 1.0),
        time_complexity="O(n²)",
        space_complexity="O(1)",
        node=func_node,
        details={
            "has_min_variable": has_min_var,
            "swap_count": len(analyzer.swaps),
        }
    )


def _detect_insertion_sort(func_node: ast.FunctionDef) -> Optional[DetectionResult]:
    """
    Detect Insertion Sort pattern:
    - Outer for loop
    - Inner while loop (shifting elements)
    - Key variable assignment before the while
    - Element shifting (arr[j+1] = arr[j]) pattern inside while
    """
    analyzer = _LoopAnalyzer()
    analyzer.visit(func_node)

    # Must have at least one for and one while
    if not analyzer.for_nodes or not analyzer.while_nodes:
        return None

    # Look for a "key" variable or similar temp variable
    has_key_var = False
    for node in ast.walk(func_node):
        if isinstance(node, ast.Name) and any(
            kw in node.id.lower() for kw in ("key", "temp", "current", "val", "value")
        ):
            has_key_var = True
            break

    # Check for shifting pattern: arr[j+1] = arr[j] or arr[j] = arr[j-1]
    has_shift = False
    for node in ast.walk(func_node):
        if isinstance(node, ast.Assign):
            # Look for subscript on both sides
            if (len(node.targets) == 1 and
                isinstance(node.targets[0], ast.Subscript) and
                isinstance(node.value, ast.Subscript)):
                if _indices_differ_by_one(node.targets[0].slice, node.value.slice):
                    has_shift = True
                    break

    confidence = 0.3
    if has_key_var:
        confidence += 0.25
    if has_shift:
        confidence += 0.25
    if analyzer.has_while:
        confidence += 0.2

    if confidence < 0.5:
        return None

    return DetectionResult(
        function_name=func_node.name,
        algorithm_name="insertion_sort",
        confidence=min(confidence, 1.0),
        time_complexity="O(n²)",
        space_complexity="O(1)",
        node=func_node,
        details={
            "has_key_variable": has_key_var,
            "has_shift_pattern": has_shift,
            "while_loop_count": len(analyzer.while_nodes),
        }
    )


# --- Public API ---

_DETECTORS = [
    _detect_bubble_sort,
    _detect_selection_sort,
    _detect_insertion_sort,
]


def detect_algorithm(source: str) -> list[DetectionResult]:
    """
    Detect known O(n²) sorting algorithms in the given Python source code.

    Returns a list of DetectionResult, one per detected function,
    sorted by confidence (highest first).
    """
    tree = ast.parse(source)
    results: list[DetectionResult] = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef):
            continue

        best_match: Optional[DetectionResult] = None
        for detector in _DETECTORS:
            result = detector(node)
            if result and (best_match is None or result.confidence > best_match.confidence):
                best_match = result

        if best_match:
            results.append(best_match)

    results.sort(key=lambda r: r.confidence, reverse=True)
    return results


def detect_from_file(filepath: str) -> list[DetectionResult]:
    """Detect algorithms from a Python file."""
    from ..utils.code_io import read_source
    source = read_source(filepath)
    return detect_algorithm(source)
