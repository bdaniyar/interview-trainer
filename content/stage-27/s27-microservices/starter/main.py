notifications = {}


def receive(event_id, booking):
    if event_id in notifications:
        if notifications[event_id] != booking:
            raise ValueError("Другая бронь с тем же ID события")
        return False
    notifications[event_id] = booking
    return True


try:
    receive("e1", "booking-7")
    # Получатель уже сделал запись. Отправитель не дождался ответа.
    raise TimeoutError
except TimeoutError:
    print("После тайм-аута:", len(notifications))

created = receive("e1", "booking-7")
print("Создали при повторе:", created)
print("Всего уведомлений:", len(notifications))
