def unreachable(links, roots):
    raise NotImplementedError


if __name__ == "__main__":
    import gc
    import weakref

    class Job:
        pass

    was_enabled = gc.isenabled()
    gc.disable()
    try:
        job = Job()
        job.callback = job
        watch = weakref.ref(job)
        del job
        print(watch() is not None)
        gc.collect()
        print(watch() is not None)
    finally:
        if was_enabled:
            gc.enable()

    try:
        links = {"a": ["b"], "b": ["a"], "c": ["a"]}
        print(unreachable(links, ["a"]))
    except NotImplementedError:
        print("Достижимость задач — допиши код выше и повтори Run.")
