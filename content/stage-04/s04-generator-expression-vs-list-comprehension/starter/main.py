def square(value):
    print("compute", value)
    return value * value

lazy = (square(x) for x in [1, 2])
eager = [square(x) for x in [1, 2]]
print(eager)
print(next(lazy))
print(list(lazy))
