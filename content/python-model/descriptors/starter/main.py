class Window:
    def __init__(self, start, end):
        raise NotImplementedError


if __name__ == "__main__":
    class Room:
        def __init__(self, price):
            self.price = price

        @property
        def price(self):
            return self._price

        @price.setter
        def price(self, value):
            if value < 0:
                raise ValueError("price")
            self._price = value

    room = Room(30)
    room.price = 0
    try:
        room.price = -1
    except ValueError:
        print("отклонено")
    print(room.price)
    print(isinstance(Room.price, property))

    try:
        w = Window(20, 60)
        w.start = 40
        print(w.duration)
    except NotImplementedError:
        print("Окно бронирования — допиши код выше и повтори Run.")
