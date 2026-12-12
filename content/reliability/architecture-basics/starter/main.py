from sqlalchemy import create_engine, text

engine = create_engine("sqlite://")
with engine.begin() as conn:
    conn.execute(text("CREATE TABLE bookings (id INTEGER PRIMARY KEY)"))
    conn.execute(text("CREATE TABLE outbox (booking_id INTEGER PRIMARY KEY)"))


def save_booking(conn, number):
    conn.execute(text("INSERT INTO bookings VALUES (:n)"), {"n": number})


def record_event(conn, number):
    conn.execute(text("INSERT INTO outbox VALUES (:n)"), {"n": number})


def place(number, fail):
    with engine.begin() as conn:
        save_booking(conn, number)
        record_event(conn, number)
        if fail:
            raise RuntimeError("before commit")


for number, fail in [(7, True), (8, False)]:
    try:
        place(number, fail)
    except RuntimeError as error:
        print(error)
    with engine.connect() as conn:
        bookings = conn.execute(text("SELECT id FROM bookings ORDER BY id"))
        events = conn.execute(text("SELECT booking_id FROM outbox ORDER BY booking_id"))
        print(number, bookings.scalars().all(), events.scalars().all())
