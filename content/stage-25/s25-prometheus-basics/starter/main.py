def buckets(samples_ms, bounds_ms):
    raise NotImplementedError


from collections import Counter

if __name__ == "__main__":
    by_path = Counter()
    by_route = Counter()
    for book, status in [(10, 200), (12, 200), (10, 500)]:
        by_path[(f"/books/{book}", status)] += 1
        by_route[("/books/{id}", status)] += 1
    print(len(by_path), len(by_route))
    print(by_route[("/books/{id}", 200)])


if __name__ == "__main__":
    try:
        print(buckets([80, 400, 100], [100, 300]))
    except NotImplementedError:
        print("Допиши задание в начале main.py")
