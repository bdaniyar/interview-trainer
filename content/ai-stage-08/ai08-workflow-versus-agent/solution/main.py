def route_read(task, completed):
    routes = {"note": ("search_notes",), "booking": ("get_booking_summary",),
              "review": ("search_notes", "get_booking_summary")}
    if not isinstance(task, str) or task not in routes:
        return "unsupported"
    required = routes[task]
    if len(set(completed)) != len(completed) or any(step not in required for step in completed):
        return "invalid"
    for action in required:
        if action not in completed:
            return action
    return "finish"


if __name__ == "__main__":
    print(route_read("review", ("search_notes",)))
