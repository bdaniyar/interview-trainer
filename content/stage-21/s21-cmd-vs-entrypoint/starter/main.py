def launch_args(entrypoint, cmd, override):
    raise NotImplementedError


prefix = ["uvicorn", "app:app"]
defaults = ["--host", "0.0.0.0"]
custom = ["--workers", "2"]
print(*prefix, *defaults)
print(*prefix, *custom)


if __name__ == "__main__":
    try:
        print(launch_args(["python"], ["job.py"], ["-c", "print(2 + 3)"]))
    except NotImplementedError:
        print("Допиши задание в начале main.py")
