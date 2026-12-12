from concurrent.futures import ThreadPoolExecutor

def read_size(name):
    sizes = {"avatar": 120, "report": 450}
    return sizes[name]

with ThreadPoolExecutor(max_workers=2) as pool:
    pending = [pool.submit(read_size, name) for name in ("report", "avatar")]
    result = [future.result() for future in pending]
print(result)
