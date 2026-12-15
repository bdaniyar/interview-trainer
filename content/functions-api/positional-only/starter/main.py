def build_page_query(resource, /, *, limit=20, offset=0):
    raise NotImplementedError


if __name__ == "__main__":
    for options in ({}, {"limit": 2}):
        print("Опции", options)
        try:
            print(build_page_query("rooms", **options))
        except NotImplementedError:
            print("Допиши build_page_query и повтори Run.")
            break
