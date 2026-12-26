def update_profile(current, method, document):
    raise NotImplementedError


if __name__ == "__main__":
    profile = {"name": "Мира", "notify": True}
    try:
        for method in ("PUT", "PATCH"):
            print(method, update_profile(profile, method, {"name": "Алия"}))
    except NotImplementedError:
        print("Допиши update_profile в main.py")
