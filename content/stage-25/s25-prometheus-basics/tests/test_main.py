from main import buckets


def test_inclusive_boundaries_and_repeated_values():
    assert buckets([5, 2, 5, 12, 0], [0, 5, 10]) == [1, 4, 4, 5]


def test_overflow_and_unbounded_bucket():
    assert buckets([900, 500], [100, 300]) == [0, 0, 2]
    assert buckets([3, 5, 8], []) == [3]


def test_no_observations():
    assert buckets([], [2, 8]) == [0, 0, 0]
    assert buckets([], []) == [0]


def test_no_in_place_sort_or_extra_bound():
    samples = [10, 1, 3]
    bounds = [2, 9]
    assert buckets(samples, bounds) == [1, 2, 3]
    assert samples == [10, 1, 3]
    assert bounds == [2, 9]
