current = 3
seen = 2
can_resume = seen == current
print("resume", can_resume)
print("waiting", None if can_resume else current)
