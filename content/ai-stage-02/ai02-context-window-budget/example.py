window, reserve, margin = 24, 8, 4
required = 7
pair = (2, 4)
free = window - reserve - margin - required
print("free", free)
print("pair", sum(pair), sum(pair) <= free)
