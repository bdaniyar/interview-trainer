def read_report(scopes, load):
    raise NotImplementedError


if __name__ == "__main__":
    def load_sample():
        print("Загрузка отчёта")
        return {"total": 3}

    try:
        for rights in [None, set(), {"reports:read"}]:
            print(read_report(rights, load_sample))
    except NotImplementedError:
        print("Допиши read_report в main.py")
