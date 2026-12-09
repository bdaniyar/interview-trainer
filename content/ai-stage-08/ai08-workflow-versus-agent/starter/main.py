def route_read(task, completed):
    raise NotImplementedError


if __name__ == "__main__":
    print(route_read("review", ("search_notes",)))
