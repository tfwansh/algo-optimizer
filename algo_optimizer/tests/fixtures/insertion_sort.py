"""Test fixture: Insertion Sort — canonical O(n²) implementation."""


def insertion_sort(arr):
    for i in range(1, len(arr)):
        key = arr[i]
        j = i - 1
        while j >= 0 and arr[j] > key:
            arr[j + 1] = arr[j]
            j -= 1
        arr[j + 1] = key
    return arr


if __name__ == "__main__":
    data = [12, 11, 13, 5, 6]
    print(f"Original: {data}")
    print(f"Sorted:   {insertion_sort(data)}")
