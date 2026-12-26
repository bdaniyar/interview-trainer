def update_profile(current, method, document):
    if method == "PUT":
        if None in document.values():
            raise ValueError("Значения null в PUT запрещены")
        result = document.copy()
    elif method == "PATCH":
        result = current.copy()
        for key, value in document.items():
            if value is None:
                result.pop(key, None)
            else:
                result[key] = value
    else:
        raise ValueError("Метод не поддерживается")
    if "name" not in result:
        raise ValueError("Обязательное поле name")
    return result
