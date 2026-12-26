def publish(reports, name, fence, text):
    raise NotImplementedError


def release(keys, mine):
    if keys.get("report") != mine:
        return 0
    del keys["report"]
    return 1


if __name__ == "__main__":
    keys = {"report": "token-B"}
    for owner in ["token-A", "token-B"]:
        print(release(keys, owner), keys.get("report"))


if __name__ == "__main__":
    try:
        reports = {}
        print(publish(reports, "may", 8, "new"))
        print(publish(reports, "may", 7, "old"))
        print(reports)
    except NotImplementedError:
        print("Допиши задание в начале main.py")
