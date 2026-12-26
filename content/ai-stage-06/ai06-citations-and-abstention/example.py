context = {"D": 7}
current = {"D": 7}
allowed_now = set()
same = context["D"] == current.get("D")
print("same version", same)
print("release", same and "D" in allowed_now)
