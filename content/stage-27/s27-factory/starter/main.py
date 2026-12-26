def make_sender(channel, builders, timeout):
    raise NotImplementedError


def build(fmt, log):
    log.append(fmt)
    return {"format": fmt}


def eager(name, log):
    return {fmt: build(fmt, log) for fmt in ["csv", "pdf"]}[name]


def selected(name, log):
    if name not in {"csv", "pdf"}:
        raise ValueError(name)
    return build(name, log)


if __name__ == "__main__":
    for factory in [eager, selected]:
        log = []
        print(factory("pdf", log), log)


if __name__ == "__main__":
    try:
        builders = {"mail": lambda t: ("mail", t)}
        print(make_sender("mail", builders, 3))
    except NotImplementedError:
        print("Допиши задание в начале main.py")
