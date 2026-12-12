# До Run предскажи результат поиска для числа и строки.
def find_user(user_id: int) -> str | None:
    users = {7: "Aida"}
    return users.get(user_id)

print(find_user.__annotations__["user_id"] is int)
print(find_user(7))
print(find_user("7"))
