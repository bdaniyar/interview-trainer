from decimal import Decimal

total = Decimal("5.50") + Decimal("4.20")
message = f"Чек {total:.2f}"
raw = message.encode("utf-8")
print(len(message), len(raw))
print(raw.decode("utf-8"))
