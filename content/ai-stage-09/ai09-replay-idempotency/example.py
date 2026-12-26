for retry in ("K", "L"):
    receipts = {"K": "R1"}  # первая запись пережила сбой
    if retry not in receipts:
        receipts[retry] = "R2"
    print(retry, receipts[retry], len(receipts))
