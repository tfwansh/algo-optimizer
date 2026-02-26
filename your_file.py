"""
A terribly inefficient sorting implementation.
Let's see if AlgoOptimizer can fix it!
"""


def sort_my_data(data):
    """Sort a list of numbers using a naive bubble sort approach."""
    n = len(data)
    for i in range(n):
        for j in range(0, n - i - 1):
            if data[j] > data[j + 1]:
                data[j], data[j + 1] = data[j + 1], data[j]
    return data


if __name__ == "__main__":
    import random

    test = [random.randint(1, 1000) for _ in range(20)]
    print(f"Unsorted: {test}")
    print(f"Sorted:   {sort_my_data(list(test))}")
