def take(stock, guard, amount):
    with guard:
        if stock["left"] < amount:
            return False
        stock["left"] -= amount
        return True
