def index_by_id(records):
    raise NotImplementedError


if __name__ == "__main__":
    rows = [{"id": 8, "city": "Астана"}, {"id": 3, "city": "Алматы"}]
    print("До", rows)
    try:
        print("Индекс", index_by_id(rows))
        print("После", rows)
    except NotImplementedError:
        print("Допиши index_by_id и снова нажми Run.")
