def targets(pods, selector):
    raise NotImplementedError


if __name__ == "__main__":
    pods = [("p1", "api", False), ("p2", "worker", True), ("p3", "api", True)]
    selected = [(name, ready) for name, app, ready in pods if app == "api"]
    print([name for name, _ in selected])
    print([name for name, ready in selected if ready])


if __name__ == "__main__":
    try:
        pod = {"name": "p4", "labels": {"app": "api", "zone": "a"}, "ready": True}
        print(targets([pod], {"zone": "a"}))
    except NotImplementedError:
        print("Допиши задание в начале main.py")
