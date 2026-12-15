def load_id(raw):
    try:
        return int(raw)
    except ValueError:
        print("invalid id")
        raise

try:
    print(load_id("x"))
except ValueError:
    print("caller decides")
