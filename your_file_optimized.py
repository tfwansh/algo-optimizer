"""
A terribly inefficient sorting implementation.
Let's see if AlgoOptimizer can fix it!
"""

def sort_my_data(data):
    """Optimized sort using merge sort — O(n log n) time, O(n) space."""
    if len(data) <= 1:
        return data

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
    _merge_sort(data, 0, len(data) - 1)
    return data
if __name__ == '__main__':
    import random
    test = [random.randint(1, 1000) for _ in range(20)]
    print(f'Unsorted: {test}')
    print(f'Sorted:   {sort_my_data(list(test))}')