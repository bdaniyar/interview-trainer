from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

seen = []

def square(value):
    seen.append(value)
    return value * value

def main():
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as pool:
        results = list(pool.map(square, [2, 3, 4]))
    print(results)
    print(seen)

if __name__ == "__main__":
    main()
