result = ("db.local", 5432, ["read"])
pool = {result[:2]: "connection-1"}
result[2].append("write")
print(result)
print(pool[result[:2]])
