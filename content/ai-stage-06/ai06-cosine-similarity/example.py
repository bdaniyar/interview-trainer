from math import dist, hypot

q = (2, 0)
for name, point in [("A", (6, 0)), ("B", (0, 3))]:
    # Для положительного направления оси x берём проекцию на неё.
    similarity = point[0] / hypot(*point)
    print(name, similarity, round(dist(q, point), 2))
