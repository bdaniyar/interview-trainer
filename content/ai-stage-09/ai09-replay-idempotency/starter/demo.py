from pathlib import Path
from tempfile import TemporaryDirectory

from provider import LocalProvider


def show(deliver):
    with TemporaryDirectory() as folder:
        for supports_key in (True, False):
            provider = LocalProvider(
                Path(folder) / f"fixture-{supports_key}.sqlite", deduplicates=supports_key,
                failures=["after"],
            )
            try:
                result = deliver("notice-82:v3", "Move seminar to 14:00", provider,
                                 supports_key=supports_key)
            except NotImplementedError:
                print(f"deduplicate={supports_key}: not_implemented")
            else:
                print(f"deduplicate={supports_key}: {result}; effects={provider.count()}")
