def launch_args(entrypoint, cmd, override):
    words = entrypoint + (override or cmd)
    if not words:
        raise ValueError("Нет команды")
    return words
