traces = {"A": (30, 100), "B": (90, 160)}
for name, (middle, end) in traces.items():
    print(name, "search", middle, "generation", end - middle)
print("total delta", traces["B"][1] - traces["A"][1])
