"""
selection_sort.py — Selection sort pattern definition.
"""

PATTERN_NAME = "selection_sort"
TIME_COMPLEXITY = "O(n²)"
SPACE_COMPLEXITY = "O(1)"
DESCRIPTION = (
    "Selection Sort: Finds the minimum element from the unsorted portion "
    "and places it at the beginning."
)

CANONICAL_EXAMPLE = '''\
def selection_sort(arr):
    n = len(arr)
    for i in range(n):
        min_idx = i
        for j in range(i + 1, n):
            if arr[j] < arr[min_idx]:
                min_idx = j
        arr[i], arr[min_idx] = arr[min_idx], arr[i]
    return arr
'''
