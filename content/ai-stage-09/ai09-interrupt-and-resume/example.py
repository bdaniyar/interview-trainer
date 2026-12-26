current = 3
seen = 2
decision = True
approved = decision and seen == current
print("resume", approved)
print("waiting", None if approved else current)
