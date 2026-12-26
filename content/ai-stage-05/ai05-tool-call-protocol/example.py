calls = [("c1", "price"), ("c2", "seats")]
finished = [("c2", 3), ("c1", 90)]
for (wanted, name), (received, value) in zip(calls, finished):
    print(name, value, wanted == received)
