history = [{"status": "new"}, {"status": "checked"}]
alias = history
snapshot = history[:]
alias.append({"status": "sent"})
assert len(history) == 3 and len(snapshot) == 2
history[0]["status"] = "archived"
assert snapshot[0]["status"] == "archived"
print(len(history), len(snapshot), snapshot[0]["status"])
