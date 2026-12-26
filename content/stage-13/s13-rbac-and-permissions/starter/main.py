def on_note(memberships, team, action, perform):
    raise NotImplementedError


if __name__ == "__main__":
    roles = {"north": "reader", "south": "editor"}
    log = []
    try:
        for team, action in [("north", "note:edit"), ("north", "note:read"), ("south", "note:edit")]:
            print(on_note(roles, team, action, lambda: log.append((team, action))))
        print(log)
    except NotImplementedError:
        print("Допиши on_note в main.py")
