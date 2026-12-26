replies = [("B", 7, "hotels"), ("A", 7, "tickets")]
by_id = {}
by_channel = {}
for client, number, result in replies:
    by_id[number] = result
    by_channel[client, number] = result
print("by ID", len(by_id), by_id[7])
print("channel B", len(by_channel), by_channel["B", 7])
