def feed(tail, chunk):
    *messages, rest = (tail + chunk).split(b"\n")
    return messages, rest
