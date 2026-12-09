for raw in ("24", "oops"):
    try:
        print("id", int(raw))
    except ValueError:
        print("invalid id")
    except Exception:
        print("unexpected failure")
