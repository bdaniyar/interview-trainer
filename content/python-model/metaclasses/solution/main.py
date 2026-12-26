class Handler:
    registry = {}

    def __init_subclass__(cls, *, topic, **kwargs):
        if not topic or topic in Handler.registry:
            raise ValueError("invalid topic")
        super().__init_subclass__(**kwargs)
        Handler.registry[topic] = cls
