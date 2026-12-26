import json

messages = [{"role": "user", "content": "Когда заезд?"}]
saved = json.dumps({"thread": "T", "fact": "D3", "next": "draft"})
print("chat has fact field", any("fact" in m for m in messages))

# Новый исполнитель читает только сохранённую запись своего треда.
state = json.loads(saved)
print(state["thread"], state["next"], state["fact"])
