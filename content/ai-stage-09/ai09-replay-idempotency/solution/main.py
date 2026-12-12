from provider import KeyConflict, NotSent, OutcomeUnknown


def deliver(operation_key: str, payload: str, send, *, supports_key: bool) -> dict:
    uncertain = False
    for _ in range(2):
        try:
            receipt = send(operation_key, payload)
        except KeyConflict:
            return {"status": "conflict", "receipt": None}
        except OutcomeUnknown:
            uncertain = True
            if not supports_key:
                break
        except NotSent:
            # This attempt did not act. Any earlier unknown result stays unknown.
            continue
        else:
            return {"status": "sent", "receipt": receipt}
    return {"status": "reconcile" if uncertain else "not_sent", "receipt": None}


if __name__ == "__main__":
    from demo import show
    show(deliver)
