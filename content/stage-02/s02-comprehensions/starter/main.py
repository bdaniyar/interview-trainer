def active_emails(users):
    raise NotImplementedError


if __name__ == "__main__":
    users = [{"active": True, "email": email} for email in [" C@x.io ", " ", "b@x.io"]]
    print("Получено", users)
    try:
        print("Рассылка", active_emails(users))
    except NotImplementedError:
        print("Реализуй active_emails и снова нажми Run.")
