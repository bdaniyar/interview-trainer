def read_settings(env: dict[str, str]) -> dict[str, object]:
    secret = env.get("DJANGO_SECRET_KEY", "").strip()
    if not secret:
        raise ValueError("DJANGO_SECRET_KEY отсутствует")
    raw_debug = env.get("DJANGO_DEBUG", "0").strip().lower()
    if raw_debug not in {"0", "1", "false", "true"}:
        raise ValueError("Некорректный DJANGO_DEBUG")
    hosts = [host.strip() for host in env.get("DJANGO_ALLOWED_HOSTS", "").split(",") if host.strip()]
    return {"SECRET_KEY": secret, "DEBUG": raw_debug in {"1", "true"}, "ALLOWED_HOSTS": hosts}

example = read_settings({
    "DJANGO_SECRET_KEY": "synthetic-only",
    "DJANGO_DEBUG": "false",
    "DJANGO_ALLOWED_HOSTS": "api.example.test, worker.example.test",
})
assert example["DEBUG"] is False
assert example["ALLOWED_HOSTS"] == ["api.example.test", "worker.example.test"]
print(example["ALLOWED_HOSTS"])
