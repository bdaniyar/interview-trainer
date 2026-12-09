def transitions(events, max_steps):
    if type(max_steps) is not int or not 0 <= max_steps <= 4:
        raise ValueError("invalid step limit")
    steps = 0
    seen = set()
    for event in events:
        if steps >= max_steps:
            return ("exhausted", "step_budget", steps)
        steps += 1
        if event in ("note", "booking"):
            if event in seen:
                return ("exhausted", "no_progress", steps)
            seen.add(event)
        elif event in ("finish", "propose") and seen == {"note", "booking"}:
            if event == "finish":
                return ("completed", "completed", steps)
            return ("pending_approval", "pending_approval", steps)
        else:
            return ("failed", "invalid_transition", steps)
    return ("failed", "no_terminal", steps)


if __name__ == "__main__":
    print(transitions(["note", "booking", "propose"], 4))
