def process():
    count = 0

    def mark():
        print(count)
        count += 1

    try:
        mark()
    except UnboundLocalError:
        print("no local value")
    print("total", count)

process()
