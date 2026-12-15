from dataclasses import dataclass


@dataclass
class BookingWindow:
    start: int
    end: int

    # Допиши проверку, свойства и настройки из задания.


if __name__ == "__main__":
    for start, end in [(2, 5), (5, 5), (5, 4)]:
        try:
            window = BookingWindow(start, end)
        except ValueError:
            print(start, end, "отклонено")
        else:
            print(start, end, "создано", window)
