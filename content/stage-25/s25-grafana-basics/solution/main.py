def error_panel(ticks, requests, errors):
    points = []
    for tick in ticks:
        volume = requests.get(tick)
        if not volume or tick not in errors:
            value = None
        else:
            value = 100 * errors[tick] / volume
        points.append((tick, value))
    return points
