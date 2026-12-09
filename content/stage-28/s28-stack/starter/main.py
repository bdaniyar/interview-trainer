def balanced(text: str) -> bool:
    pairs = {")": "(", "]": "[", "}": "{"}
    stack: list[str] = []
    for char in text:
        if char in pairs.values():
            stack.append(char)
        elif char not in pairs or not stack or stack.pop() != pairs[char]:
            return False
    return not stack

assert balanced("{[()]}") and balanced("")
assert not balanced("([)]") and not balanced(")(")
assert not balanced("[[") and not balanced("(a)")
print("Обычные и отрицательные сценарии прошли")
