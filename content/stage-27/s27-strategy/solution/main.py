def next_attempt(attempt, remaining_ms, delay_for):
    if remaining_ms == 0:
        return None
    delay = delay_for(attempt)
    if delay is None or delay >= remaining_ms:
        return None
    return delay
