def total(lookup, room, nights):
    return lookup(room) * nights


def catalog(room):
    return {"A": 3500}[room]


def partner(room):
    return {"A": 35}[room]


def normalized(room):
    return 100 * partner(room)


if __name__ == "__main__":
    for lookup in [catalog, partner, normalized]:
        print(total(lookup, "A", 2))
