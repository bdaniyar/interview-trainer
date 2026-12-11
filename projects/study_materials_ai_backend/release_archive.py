"""Build and check a reproducible, source-only P9 release archive."""

import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile


PROJECT = "projects/study_materials_ai_backend"
INDEX = "P9-MANIFEST.json"
CANARY = re.compile(rb"PYTHORIA_" rb"P9_PRIVATE_[A-Za-z0-9]{16,}")
REQUIRED = {"LICENSE", *(f"{PROJECT}/{name}" for name in ("Dockerfile", "compose.yaml", "requirements.txt"))}


def git_files(repository: Path, reference: str) -> tuple[str, dict[str, bytes]]:
    commit = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", f"{reference}^{{commit}}"],
        cwd=repository, text=True,
    ).strip()
    source = subprocess.check_output(
        ["git", "archive", "--format=tar", commit, "--", "LICENSE", PROJECT], cwd=repository
    )
    return commit, read_files(source)


def read_files(archive: bytes) -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:*") as tar:
        for member in tar:
            if member.isdir():
                continue
            if not member.isfile() or member.name in files:
                raise ValueError(f"unexpected or repeated archive entry: {member.name}")
            entry = tar.extractfile(member)
            if entry is None:
                raise ValueError(f"unreadable archive entry: {member.name}")
            with entry:
                files[member.name] = entry.read()
    return files


def manifest_for(files: dict[str, bytes], commit: str, model_revision: str) -> dict:
    if not REQUIRED <= files.keys():
        raise ValueError("release archive is missing required source files")
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit):
        raise ValueError("invalid source commit")
    if not re.fullmatch(r"fixture-[a-z-]+-v[1-9][0-9]*", model_revision):
        raise ValueError("invalid model revision")
    for name, data in files.items():
        parts = PurePosixPath(name).parts
        if (name != "LICENSE" and not name.startswith(PROJECT + "/")) or ".." in parts:
            raise ValueError(f"unexpected source path: {name}")
        if CANARY.search(data):
            raise ValueError(f"synthetic private marker in {name}")
    return {
        "format": 1,
        "source_commit": commit,
        "model_revision": model_revision,
        "sha256": {name: hashlib.sha256(data).hexdigest() for name, data in sorted(files.items())},
    }


def archive_bytes(files: dict[str, bytes], commit: str, model_revision: str) -> bytes:
    index = json.dumps(manifest_for(files, commit, model_revision), indent=2).encode() + b"\n"
    output = io.BytesIO()
    with gzip.GzipFile(fileobj=output, mode="wb", filename="", mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode="w") as tar:
            for name, data in sorted({**files, INDEX: index}.items()):
                member = tarfile.TarInfo(name)
                member.size = len(data)
                member.mode = 0o644
                tar.addfile(member, io.BytesIO(data))
    return output.getvalue()


def verify_archive(archive: bytes) -> dict:
    files = read_files(archive)
    try:
        index = json.loads(files.pop(INDEX))
        expected = manifest_for(files, index["source_commit"], index["model_revision"])
    except (KeyError, TypeError) as exc:
        raise ValueError("missing or invalid release manifest") from exc
    if index != expected:
        raise ValueError("release archive does not match the manifest")
    return expected


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    build = modes.add_parser("build")
    build.add_argument("output", type=Path)
    build.add_argument("--ref", default="HEAD")
    build.add_argument("--model", default="fixture-grounded-v1")
    check = modes.add_parser("check")
    check.add_argument("archive", type=Path)
    args = parser.parse_args()

    if args.command == "build":
        root = Path(__file__).resolve().parents[2]
        commit, files = git_files(root, args.ref)
        archive = archive_bytes(files, commit, args.model)
        with args.output.open("xb") as stream:
            stream.write(archive)
    else:
        archive = args.archive.read_bytes()
    report = verify_archive(archive)
    print(json.dumps({
        "archive_sha256": hashlib.sha256(archive).hexdigest(),
        "source_commit": report["source_commit"],
        "model_revision": report["model_revision"],
        "files_checked": len(report["sha256"]),
    }))


if __name__ == "__main__":
    main()
