from collections import Counter

counts = Counter()

def reserve(subject, action, now):
    window_seconds = 60
    window = now // window_seconds
    key = (subject, action, window)
    if counts[key] >= 2:
        return 429, window_seconds - now % window_seconds
    counts[key] += 1
    return 202, None

assert reserve("user-7", "report", now=10) == (202, None)
assert reserve("user-7", "report", now=20) == (202, None)
assert reserve("user-7", "report", now=40) == (429, 20)
assert reserve("user-8", "report", now=40) == (202, None)
assert reserve("user-7", "report", now=60) == (202, None)
print("лимит действует отдельно для каждого пользователя и окна")
