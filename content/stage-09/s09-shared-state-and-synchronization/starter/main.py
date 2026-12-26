def take(stock, guard, amount):
    raise NotImplementedError


from concurrent.futures import ThreadPoolExecutor
from threading import Lock

seen = set()
guard = Lock()


def first_visit(key):
    with guard:
        if key in seen:
            return False
        seen.add(key)
        return True


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=2) as pool:
        print(sorted(pool.map(first_visit, ["k4", "k4"])))


if __name__ == "__main__":
    try:
        stock = {"left": 3}
        print(take(stock, guard, 2), take(stock, guard, 2), stock)
    except NotImplementedError:
        print("Допиши задание в начале main.py")
