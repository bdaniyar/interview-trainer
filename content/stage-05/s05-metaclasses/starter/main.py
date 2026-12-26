def make_model(name, base, table):
    raise NotImplementedError


if __name__ == "__main__":
    class Schema(type):
        def __new__(mcls, name, bases, namespace):
            print("схема", name)
            namespace["fields"] = tuple(
                key for key in namespace if key.startswith("col_")
            )
            return super().__new__(mcls, name, bases, namespace)

    class Room(metaclass=Schema):
        col_id = "int"
        label = "номер"

    room = Room()
    another = Room()
    print(Room.fields)
    print(type(room).__name__, type(Room).__name__)

    try:
        Bill = make_model("Bill", object, "bills")
        print(Bill.__name__, Bill.table)
    except NotImplementedError:
        print("Конструктор модели — допиши код выше и повтори Run.")
