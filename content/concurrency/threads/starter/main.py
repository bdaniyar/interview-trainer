from threading import Lock, Thread

balances = {"total": 0}
lock = Lock()

def add_batch(amount):
    for _ in range(100):
        with lock:
            old = balances["total"]
            balances["total"] = old + amount

threads = [Thread(target=add_batch, args=(1,)), Thread(target=add_batch, args=(2,))]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()
print(balances["total"])
