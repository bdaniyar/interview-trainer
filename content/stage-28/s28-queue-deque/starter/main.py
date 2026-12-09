from collections import deque

def breadth_first(graph: dict[str, list[str]], start: str) -> list[str]:
    queue = deque([start])
    seen = {start}
    order = []
    while queue:
        node = queue.popleft()
        order.append(node)
        for neighbor in graph.get(node, []):
            if neighbor not in seen:
                seen.add(neighbor)
                queue.append(neighbor)
    return order

routes = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": ["A"]}
assert breadth_first(routes, "A") == ["A", "B", "C", "D"]
assert breadth_first(routes, "isolated") == ["isolated"]
print(breadth_first(routes, "A"))
