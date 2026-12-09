from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock


def sell(use_lock):
    remaining = 1
    read_finished = Barrier(2, timeout=2)
    lock = Lock()

    def attempt():
        nonlocal remaining
        if use_lock:
            with lock:
                if remaining == 0:
                    return False
                remaining -= 1
                return True

        old_value = remaining
        read_finished.wait()
        if old_value == 0:
            return False
        remaining = old_value - 1
        return True

    with ThreadPoolExecutor(max_workers=2) as pool:
        work = [pool.submit(attempt) for _ in range(2)]
        accepted = sum(job.result() for job in work)
    return accepted, remaining


print(sell(False))
print(sell(True))
