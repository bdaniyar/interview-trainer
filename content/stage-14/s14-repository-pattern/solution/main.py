def latest_paid(db, account, room):
    row = db.execute(
        "SELECT id FROM payments WHERE account = :account AND room = :room AND status = 'paid' "
        "ORDER BY day DESC, id DESC LIMIT 1",
        {"account": account, "room": room},
    ).fetchone()
    return None if row is None else row[0]
