class UploadBudget:
    def __init__(self, limit):
        raise NotImplementedError

    def __call__(self, size):
        raise NotImplementedError


if __name__ == "__main__":
    class Region:
        def __init__(self, prefix):
            self.prefix = prefix

        def __call__(self, code: str) -> bool:
            return code.startswith(self.prefix + "-")

    check = Region("kz")
    codes = ["kz-7", "kz2-1", "uz-3"]
    print(list(filter(check, codes)))
    print(list(filter(Region("uz"), codes)))

    try:
        budget = UploadBudget(5)
        print(budget(4), budget(2), budget(1), budget.remaining)
    except NotImplementedError:
        print("Остаток загрузки — допиши код выше и повтори Run.")
