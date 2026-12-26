def publish(reports, name, fence, text):
    if name in reports and fence <= reports[name][0]:
        return False
    reports[name] = (fence, text)
    return True
