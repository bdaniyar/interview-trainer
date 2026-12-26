from fractions import Fraction

k = 2
for doc, ranks in [("A", [1]), ("B", [2, 2]), ("C", [1])]:
    print(doc, sum(Fraction(1, k + rank) for rank in ranks))
