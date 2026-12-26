def status(seconds):
    if seconds == -2:
        return "нет ключа"
    if seconds == -1:
        return "без срока"
    return f"остаток {seconds} с"


for result in [60, 0, -1, -2]:
    print(status(result))
