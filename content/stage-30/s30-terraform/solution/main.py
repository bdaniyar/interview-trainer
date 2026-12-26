def deletions(plan):
    return [
        item["address"]
        for item in plan.get("resource_changes", [])
        if "delete" in item["change"]["actions"]
    ]
