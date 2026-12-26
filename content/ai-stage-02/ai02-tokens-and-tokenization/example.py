pieces = {"A": ["лето", "!"], "B": ["ле", "то", "!"]}
limit = 4
for name, parts in pieces.items():
    framed = ["S", *parts, "E"]
    print(name, len(framed), len(framed) <= limit)
