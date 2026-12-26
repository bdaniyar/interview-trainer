def deletions(plan):
    raise NotImplementedError


if __name__ == "__main__":
    changes = [
        {"address": "demo_db.main", "change": {"actions": ["delete", "create"]}},
        {"address": "demo_api.web", "change": {"actions": ["create", "delete"]}},
    ]
    for item in changes:
        actions = item["change"]["actions"]
        print(item["address"], actions[0])


if __name__ == "__main__":
    try:
        plan = {"resource_changes": [{"address": "demo.x", "change": {"actions": ["delete"]}}]}
        print(deletions(plan))
    except NotImplementedError:
        print("Допиши задание в начале main.py")
