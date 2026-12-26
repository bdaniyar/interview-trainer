rows = [(3, 8, 'paid'), (1, 8, 'paid'), (2, 9, 'new'), (4, 9, 'paid')]
ordered = sorted((created, key) for key, created, status in rows if status == 'paid')
first = ordered[:2]
second = [row for row in ordered if row > first[-1]][:2]
print([key for _, key in first])
print([key for _, key in second])
