"""
bubble_sort.py — Bubble sort pattern definition.

Provides AST pattern matching rules specific to bubble sort detection.
This module is used as a reference pattern by the ast_detector.
"""

# Bubble Sort characteristics:
# 1. Two nested for loops (or for + while)
# 2. Comparison of adjacent elements: arr[j] > arr[j+1]
# 3. Swap of adjacent elements: arr[j], arr[j+1] = arr[j+1], arr[j]
# 4. The outer loop usually iterates n-1 times
# 5. The inner loop range typically shrinks: range(0, n-i-1)

PATTERN_NAME = "bubble_sort"
TIME_COMPLEXITY = "O(n²)"
SPACE_COMPLEXITY = "O(1)"
DESCRIPTION = (
    "Bubble Sort: Repeatedly steps through the list, compares adjacent elements, "
    "and swaps them if they are in the wrong order."
)

# Canonical example for testing
CANONICAL_EXAMPLE = '''\
def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr
'''

# Variant with while loop
VARIANT_WHILE = '''\
def bubble_sort(arr):
    n = len(arr)
    swapped = True
    while swapped:
        swapped = False
        for i in range(1, n):
            if arr[i - 1] > arr[i]:
                arr[i - 1], arr[i] = arr[i], arr[i - 1]
                swapped = True
        n -= 1
    return arr
'''
