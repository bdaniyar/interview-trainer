"""The release artifact reproduces and rejects changed data or fixture secrets."""

import io
import tarfile

import pytest

from projects.study_materials_ai_backend.release_archive import (
    PROJECT,
    REQUIRED,
    archive_bytes,
    read_files,
    verify_archive,
)


FILES = dict.fromkeys(REQUIRED, b"synthetic fixture")
COMMIT = "f" * 40
MODEL = "fixture-grounded-v1"


def test_reproducible_archive_with_verified_manifest():
    artifact = archive_bytes(FILES, COMMIT, MODEL)
    assert artifact == archive_bytes(dict(reversed(list(FILES.items()))), COMMIT, MODEL)
    report = verify_archive(artifact)
    assert report["source_commit"] == COMMIT
    assert report["model_revision"] == MODEL
    assert set(report["sha256"]) == REQUIRED


def test_release_archive_rejects_a_synthetic_secret():
    canary = b"PYTHORIA_P9_" + b"PRIVATE_fixtureOnly123456"
    files = {**FILES, f"{PROJECT}/verification.json": canary}
    with pytest.raises(ValueError, match="synthetic private marker"):
        archive_bytes(files, COMMIT, MODEL)


def test_release_archive_rejects_tampered_source():
    contents = read_files(archive_bytes(FILES, COMMIT, MODEL))
    contents["LICENSE"] = b"modified after build"
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w") as tar:
        for name, data in contents.items():
            member = tarfile.TarInfo(name)
            member.size = len(data)
            tar.addfile(member, io.BytesIO(data))
    with pytest.raises(ValueError, match="does not match"):
        verify_archive(output.getvalue())
