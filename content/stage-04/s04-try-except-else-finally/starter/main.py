def parse_optional_int(value):
    raise NotImplementedError


if __name__ == "__main__":
    for raw in ("7", "4.2", None):
        print("Вход", repr(raw))
        try:
            print("Значение", parse_optional_int(raw))
        except NotImplementedError:
            print("Реализуй parse_optional_int и повтори Run.")
            break
        except ValueError as error:
            print("Ошибка", str(error), "причина", type(error.__cause__).__name__)
