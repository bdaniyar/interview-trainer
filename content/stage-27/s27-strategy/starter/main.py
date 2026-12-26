def next_attempt(attempt, remaining_ms, delay_for):
    raise NotImplementedError


def fixed(grams):
    return 150


def per_kilo(grams):
    return 100 * ((grams + 999) // 1000)


def checkout(goods, grams, tariff):
    return goods + tariff(grams)


if __name__ == "__main__":
    for tariff in [fixed, per_kilo]:
        print(checkout(2000, 1001, tariff))


if __name__ == "__main__":
    try:
        def linear(attempt):
            return 50 * attempt


        print(next_attempt(2, 101, linear))
        print(next_attempt(2, 100, linear))
    except NotImplementedError:
        print("Допиши задание в начале main.py")
