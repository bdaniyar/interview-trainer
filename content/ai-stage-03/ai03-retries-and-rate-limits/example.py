deadline, now = 5, 0
for status, wait in [(429, 2), (503, 1), (200, 0)]:
    print("send", now)
    now += 1
    if status == 200 or now + wait >= deadline:
        break
    now += wait
