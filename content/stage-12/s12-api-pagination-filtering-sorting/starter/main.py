def orders_page(rows, status, limit=2, after=None):
    raise NotImplementedError


if __name__ == "__main__":
    sample = [(9, 20, "new"), (3, 10, "new"), (2, 20, "new")]
    try:
        first = orders_page(sample, "new", limit=1)
        print(first)
        print(orders_page(sample, "new", after=first[1]))
    except NotImplementedError:
        print("Допиши orders_page в main.py")
