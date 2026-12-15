from functools import cache

def log(function):
    def wrapper(key):
        print("запрос", key)
        return function(key)
    return wrapper

@log
@cache
def price(key):
    print("расчёт", key)
    return key * 10

print(price(7))
print(price(7))
