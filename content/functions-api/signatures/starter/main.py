# До Run предскажи значение active в каждом вызове.
def create_user(email, active=True):
    return {"email": email, "active": active}

print(create_user("a@example.org"))
print(create_user("b@example.org", active=False))
