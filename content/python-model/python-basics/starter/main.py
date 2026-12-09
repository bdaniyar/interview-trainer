class MagicBox:
    """Объект сообщения с поддержкой стандартных протоколов Python."""

    def __init__(self, text):
        self.text = text

    # Добавь методы, которые определяют str, repr, len и bool.


filled = MagicBox("Coding is magic")
empty = MagicBox("")

# Запиши результаты в переменные ниже
filled_str = None
filled_repr = None
filled_len = None
filled_bool = None
empty_bool = None
