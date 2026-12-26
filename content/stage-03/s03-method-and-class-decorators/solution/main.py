from functools import wraps


def label(cls):
    cls.event_name = cls.__name__
    return cls


def audit(method):
    @wraps(method)
    def wrapper(self, *args, **kwargs):
        self.events.append((self.event_name, method.__name__))
        return method(self, *args, **kwargs)
    return wrapper
