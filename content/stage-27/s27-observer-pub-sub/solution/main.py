def notify(listeners, event):
    failed = []
    for i, handler in enumerate(tuple(listeners)):
        try:
            handler(event)
        except Exception:
            failed.append(i)
    return failed
