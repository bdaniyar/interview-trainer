chunks = {"a": "зал 4", "b": "18:00"}
selected = "b"  # заранее заданный результат поиска
calls = []


def generate(key, evidence):
    calls.append(key)
    return f"{evidence} [{key}]"


for budget in (4, 5):
    text = chunks[selected]
    if len(text.encode()) > budget:
        print("skip")
    else:
        print(generate(selected, text))
print("calls", len(calls))
