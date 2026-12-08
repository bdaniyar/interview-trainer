def budget_trace(events, steps, calls, output_bytes):
    limits = (steps, calls, output_bytes)
    if any(type(item) is not int or item < 0 for item in limits):
        raise ValueError("invalid limits")
    started = []
    for kind, size in events:
        if kind not in ("model", "tool") or type(size) is not int or size < 0 or (kind == "model" and size):
            raise ValueError("invalid event")
        if kind == "model":
            if steps == 0:
                return ("step_budget", tuple(started))
            steps -= 1
        else:
            if calls == 0:
                return ("call_budget", tuple(started))
            calls -= 1
        started.append(kind)
        if kind == "tool":
            if size > output_bytes:
                return ("output_budget", tuple(started))
            output_bytes -= size
    return ("completed", tuple(started))


if __name__ == "__main__":
    print(budget_trace([("model",0),("tool",3),("model",0)],1,1,8))
