class Order:
    def __new__(cls):
        return object.__new__(SpecialOrder)

    def __init__(self):
        print("init")

class SpecialOrder(Order):
    pass

result = Order()
print(type(result).__name__)
