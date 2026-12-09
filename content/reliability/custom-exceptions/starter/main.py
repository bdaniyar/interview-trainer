class BookingConflict(Exception):
    def __init__(self, room_id):
        super().__init__("slot already reserved")
        self.room_id = room_id


def reserve(room_id, occupied):
    if occupied:
        raise BookingConflict(room_id)
    return room_id


for busy in (False, True):
    try:
        print("201", reserve(42, busy))
    except BookingConflict as exc:
        print("409", exc.room_id)
