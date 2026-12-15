class TraceMixin:
    def handle(self):
        return ["trace", *super().handle()]

class ValidateMixin:
    def handle(self):
        return ["validate", *super().handle()]

class Handler:
    def handle(self):
        return ["handler"]

class ApiHandler(TraceMixin, ValidateMixin, Handler):
    pass

print([cls.__name__ for cls in ApiHandler.__mro__])
print(ApiHandler().handle())
