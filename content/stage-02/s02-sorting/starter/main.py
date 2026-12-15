def sort_events(events):
    raise NotImplementedError


if __name__ == "__main__":
    events = [
        {"id": "Z", "created_at": 5},
        {"id": "M", "created_at": 7},
        {"id": "A", "created_at": 7},
    ]
    print("До", events)
    try:
        print("По времени", sort_events(events))
        print("После", events)
    except NotImplementedError:
        print("Реализуй sort_events, затем повтори Run.")
