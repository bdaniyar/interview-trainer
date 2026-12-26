source = {42: "available"}
cached = {}
reads = 0

def get_product(product_id):
    global reads
    if product_id in cached:
        return cached[product_id]
    reads += 1
    value = source.get(product_id)
    if value is not None:
        cached[product_id] = value
    return value

print(get_product(42), reads)
source[42] = "sold"
print(get_product(42), reads)
cached.pop(42)
print(get_product(42), reads)
