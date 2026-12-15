class BadCart:
    items = []

class Cart:
    def __init__(self):
        self.items = []

a, b = Cart(), Cart()
a.items.append(1)
print(a.items, b.items, a.items is b.items)
