from bisect import bisect_left

def first_at_or_after(values: list[int], threshold: int) -> int:
    lo, hi = 0, len(values)
    while lo < hi:
        mid = (lo + hi) // 2
        if values[mid] < threshold:
            lo = mid + 1
        else:
            hi = mid
    return lo

timestamps = [5, 12, 12, 27]
cases = [(timestamps, 12, 1), (timestamps, 15, 3), (timestamps, 28, 4), ([], 7, 0)]
for values, threshold, expected in cases:
    assert first_at_or_after(values, threshold) == bisect_left(values, threshold) == expected
print([first_at_or_after(values, threshold) for values, threshold, _ in cases])
