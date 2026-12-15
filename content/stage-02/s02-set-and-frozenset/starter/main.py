def normalize_scopes(scopes):
    raise NotImplementedError


if __name__ == "__main__":
    scopes = [" View Reports ", "VIEWREPORTS", "view reports"]
    print("Получено", scopes)
    try:
        print("Права", sorted(normalize_scopes(scopes)))
    except NotImplementedError:
        print("Допиши normalize_scopes и повтори Run.")
