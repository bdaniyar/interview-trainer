def incident_ids(events, route, release, environment, start, end):
    raise NotImplementedError


import traceback


def average(total, count):
    return total / count


def report():
    return average(250, 0)


if __name__ == "__main__":
    try:
        print(report())
    except ZeroDivisionError as error:
        frames = traceback.extract_tb(error.__traceback__)
        print(type(error).__name__)
        print([frame.name for frame in frames[-2:]])


if __name__ == "__main__":
    try:
        event = {"id": "x", "route": "/pay", "release": "v3", "environment": "lab", "time": 9}
        print(incident_ids([event], "/pay", "v3", "lab", 9, 11))
    except NotImplementedError:
        print("Допиши задание в начале main.py")
