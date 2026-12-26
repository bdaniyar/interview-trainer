def targets(pods, selector):
    return [
        pod["name"]
        for pod in pods
        if pod["ready"] and all(pod["labels"].get(k) == v for k, v in selector.items())
    ]
