labels = {(2, 3): "склад"}
for key in [(2, 3), [2, 3], (2, [3])]:
    try:
        print(key, labels.get(key))
    except TypeError as error:
        print(key, type(error).__name__)
