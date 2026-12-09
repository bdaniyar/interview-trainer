from threading import Event, Thread

started = Event()
ready = Event()


def wait_for_response():
    print("worker waiting")
    started.set()
    if not ready.wait(timeout=2):
        raise RuntimeError("mock response timeout")
    print("worker resumed")


worker = Thread(target=wait_for_response)
worker.start()
assert started.wait(timeout=2)
print("main can work")
ready.set()
worker.join()
