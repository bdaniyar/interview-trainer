answer_hour = 14
receipts = {"R1", "R2"}
fact_ok = answer_hour == 14
effect_ok = len(receipts) == 1
print("fact", fact_ok)
print("effect", effect_ok)
print("case", fact_ok and effect_ok)
