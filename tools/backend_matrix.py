"""Join the published Backend catalogue, actual lab registrations and human review.

Run from the repository root with python -m tools.backend_matrix [--check].
No inference of teaching quality from file structure or execution results.
"""
import argparse
import ast
import csv
import io
import json
import re
from collections import Counter
from pathlib import Path

from backend.app.content import content_repo
from backend.app.index_routes import SPECS
from backend.app.main import lesson_workspace
from backend.app.sql_content import REGISTRY
from backend.app.transaction_routes import LESSONS, TASKS

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/content-quality"
MATRIX = DOCS / "BACKEND_MATRIX.tsv"
CRITERIA = ("accuracy", "clarity", "mental_model", "progression", "examples",
            "relevance", "exercise", "freshness")


def read_rows(name):
    with (DOCS / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def unique(rows, key):
    result = {}
    for row in rows:
        if row[key] in result:
            raise ValueError(f"Duplicate {key}: {row[key]}")
        result[row[key]] = row
    return result


def activity(lesson, kind):
    slug = lesson["slug"]
    if kind == "sql":
        return "SQL Check", REGISTRY[lesson["id"]].task_id
    if kind == "index":
        return "Index Check", SPECS[slug].id
    if kind == "transaction":
        if slug in TASKS:
            return "Transaction Check", TASKS[slug][1]
        return "Сценарий A/B", ""
    if kind == "project":
        return "Локальный Check", "py.pool.11.14.lifecycle-v1"
    if kind == "postgres_examples":
        return "Локальные примеры PostgreSQL", ""
    if kind != "python":
        raise ValueError(f"Unknown workspace {kind}")
    if lesson["has_task"]:
        return "Python Check", slug
    return "Самопроверка", ""


def starter_kind(path):
    """Describe the editor at first open, without claiming the program passed."""
    if not path.is_file():
        return "без main.py"
    body = ast.parse(path.read_text(encoding="utf-8")).body
    if any(not (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant)
                and isinstance(stmt.value.value, str)) for stmt in body):
        return "есть код"
    return "заметка"


def build_rows():
    inventory = [row for row in read_rows("LESSON_INVENTORY.tsv")
                 if row["track"] == "Backend" and row["status"] == "published"]
    reviews = unique(read_rows("LESSON_REVIEW.tsv"), "lesson_id")
    lessons = unique([row for m in content_repo.modules() for row in m["lessons"]], "id")
    course = json.loads((ROOT / "content/course.json").read_text(encoding="utf-8"))
    snapshot = unique([row for m in course["modules"] for row in m["lessons"]], "id")
    if lessons.keys() != unique(inventory, "lesson_id").keys() or lessons.keys() != snapshot.keys():
        raise ValueError("Published IDs disagree between inventory, content and course.json")
    slugs = unique(list(lessons.values()), "slug")
    if REGISTRY.keys() - lessons.keys() or (LESSONS.keys() | SPECS.keys()) - slugs.keys() or TASKS.keys() - LESSONS.keys():
        raise ValueError("Lab registration outside the published catalogue")
    for item in inventory:
        key, slug = item["lesson_id"], item["slug"]
        meta, review = lessons[key], reviews[key]
        if meta["slug"] != slug or any(meta[k] != snapshot[key][k] for k in ("slug", "has_task", "xp")):
            raise ValueError(f"Catalogue mismatch for {key}")
        source = ROOT / item["source"]
        if source.parent.name != slug or review["source"] != item["source"]:
            raise ValueError(f"Incorrect path for {key}")
        kind = lesson_workspace(meta)
        practice, task = activity(meta, kind)
        links = sorted(set(re.findall(r"projects/([a-z_]+)", source.read_text(encoding="utf-8"))))
        gaps = [k for k in CRITERIA if not review[k] or int(review[k]) < 4]
        yield {
            "number": item["number"], "lesson_id": key, "title": meta["title"],
            "workspace": kind, "practice": practice, "task_or_slug": task,
            "python_starter": starter_kind(source.parent / "starter/main.py") if kind == "python" else "",
            "tx_scenarios": ", ".join(LESSONS.get(slug, ())),
            "project_mentions": ", ".join(links),
            "below_target": ", ".join(gaps), **{k: review[k] for k in CRITERIA},
            "review_evidence": review["evidence"], "limits": review["limits"],
            "source": item["source"],
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows = list(build_rows())
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    if args.check:
        if MATRIX.read_text(encoding="utf-8") != buf.getvalue():
            raise SystemExit("Outdated matrix. Run python -m tools.backend_matrix")
    else:
        MATRIX.write_text(buf.getvalue(), encoding="utf-8")
    print(len(rows), dict(Counter(r["practice"] for r in rows)))
    print(dict(Counter(r["below_target"] or "meets_target" for r in rows)))


if __name__ == "__main__":
    main()
