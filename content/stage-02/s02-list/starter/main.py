events = [["created"]]
snapshot = events[:]
snapshot[0].append("paid")
snapshot.append(["sent"])
print(events)
print(snapshot)
print(events[0] is snapshot[0])
