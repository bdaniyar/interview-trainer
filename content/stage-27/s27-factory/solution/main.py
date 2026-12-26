def make_sender(channel, builders, timeout):
    try:
        build = builders[channel]
    except KeyError as exc:
        raise ValueError(channel) from exc
    return build(timeout)
