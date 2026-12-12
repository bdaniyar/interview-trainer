# До Run предскажи, когда изменится список.
events = []

def notify(number):
    events.append(number)

handlers = {"created": notify}
print(events)
handler = handlers["created"]
handler(17)
print(events)
