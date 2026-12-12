from sqlalchemy import create_engine, text


def reserve_one(conn, room):
    result = conn.execute(
        text("""
            UPDATE inventory SET available = available - 1
            WHERE id = :room AND available > 0
            RETURNING id
        """),
        {"room": room},
    )
    return result.scalar_one_or_none()


engine = create_engine("sqlite:///:memory:")
with engine.begin() as conn:
    conn.execute(text("CREATE TABLE inventory(id INTEGER PRIMARY KEY, available INTEGER)"))
    conn.execute(text("INSERT INTO inventory VALUES (1, 1)"))
    print("Первая попытка:", reserve_one(conn, 1))
    print("Вторая попытка:", reserve_one(conn, 1))
    print("Остаток:", conn.execute(text("SELECT available FROM inventory")).scalar_one())
