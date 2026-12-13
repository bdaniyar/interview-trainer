def add_and_flush(session, entity):
    raise NotImplementedError


if __name__ == "__main__":
    from sqlalchemy import create_engine, select
    from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

    class Base(DeclarativeBase):
        pass

    class Booking(Base):
        __tablename__ = "bookings"
        id: Mapped[int] = mapped_column(primary_key=True)
        room: Mapped[int]

    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        booking = Booking(room=207)
        print("До вызова, id:", booking.id)
        try:
            result = add_and_flush(session, booking)
        except NotImplementedError:
            print("Дополни add_and_flush и повтори Run.")
        else:
            print("Тот же объект:", result is booking, "id:", booking.id)
            session.rollback()
            with Session(engine) as reader:
                print("После rollback:", reader.scalars(select(Booking.room)).all())
