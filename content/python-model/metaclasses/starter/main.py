class Handler:
    registry = {}

    def __init_subclass__(cls, *, topic, **kwargs):
        raise NotImplementedError


if __name__ == "__main__":
    class Exporter:
        def __init_subclass__(cls, *, format, **kwargs):
            super().__init_subclass__(**kwargs)
            print("проверка", cls.__name__, cls.extension)
            if cls.extension != "." + format:
                raise ValueError("extension")

    class Csv(Exporter, format="csv"):
        extension = ".csv"

    first = Csv()
    second = Csv()
    print(first.extension, second.extension)

    try:
        class Mail(Handler, topic="mail"):
            pass

        print(Handler.registry["mail"] is Mail)
    except NotImplementedError:
        print("Регистрация обработчиков — допиши код выше и повтори Run.")
