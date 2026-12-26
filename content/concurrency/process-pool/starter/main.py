def collect(pool, worker, items):
    raise NotImplementedError


from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context


def peak(samples):
    return max(samples)


if __name__ == "__main__":
    hours = {"09": [5, 2], "10": [], "11": [7, 8]}
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as pool:
        jobs = {h: pool.submit(peak, xs) for h, xs in hours.items()}
        for h, job in jobs.items():
            try:
                print(h, job.result())
            except ValueError:
                print(h, "нет данных")


if __name__ == "__main__":
    try:
        with ProcessPoolExecutor(max_workers=1, mp_context=get_context("spawn")) as pool:
            print(collect(pool, int, ["03", "1", "03"]))
    except NotImplementedError:
        print("Допиши задание в начале main.py")
