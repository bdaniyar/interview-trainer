class InvalidUserId(ValueError):
    pass


def parse_user_id(raw):
    try:
        return int(raw)
    except ValueError as exc:
        raise InvalidUserId("id должен быть целым числом") from exc


try:
    parse_user_id("oops")
except InvalidUserId as error:
    print(type(error).__name__)
    print(type(error.__cause__).__name__)
