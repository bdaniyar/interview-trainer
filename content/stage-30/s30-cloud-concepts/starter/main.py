if __name__ == "__main__":
    local = {"A": {}, "B": {}}
    objects = {}
    key = "photo/7"
    local["A"][key] = b"png"
    objects[key] = b"png"
    print(local["B"].get(key), objects.get(key))
    local["A"] = {}
    print(local["A"].get(key), objects.get(key))
