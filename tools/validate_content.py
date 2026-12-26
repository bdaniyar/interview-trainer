"""Validate curriculum metadata, published lessons and executable solutions."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter

try:
    from .ai_content import validate_ai
    from .content_quality import audit, write_audit
except ImportError:  # direct script execution
    from ai_content import validate_ai
    from content_quality import audit, write_audit
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
REQUIRED_METADATA = {
    "id",
    "slug",
    "title",
    "module_slug",
    "module_title",
    "order",
    "priority",
    "interview_probability",
    "market_frequency",
    "market_evidence",
    "prerequisites",
    "modes",
    "tracks",
    "content_status",
    "last_verified",
}
REQUIRED_HEADINGS = {
    "## Учебные цели",
    "## Теория",
    "## Модель понимания",
    "## Что нужно знать на Junior",
    "## Примеры кода",
    "## Типичные ошибки",
    "## Практика",
    "## Вопросы с собеседований",
    "## Хорошие ответы",
    "## Критерии хорошего ответа",
    "## Задача",
    "## Шпаргалка",
    "## Источники",
}
PLACEHOLDERS = {"Материал урока пока не добавлен", "Задача будет добавлена позже", "Учебный блок:"}
BOILERPLATE = {
    "своими словами и связать с backend-сценарием",
    "код проходит простой happy path, но ломается при повторном вызове",
    "Как изменится решение при повторном запросе, ошибке dependency",
    "ответ по схеме «определение → механизм → пример → ограничение»",
    "Проверь модель вопросами: кто владеет состоянием",
}
RUSSIAN_PROSE_SECTIONS = {
    "Теория",
    "Модель понимания",
    "Что нужно знать на Junior",
    "Типичные ошибки",
    "Практика",
    "Хорошие ответы",
    "Критерии хорошего ответа",
    "Шпаргалка",
}


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def english_only_prose(markdown: str) -> list[tuple[int, str]]:
    """Find English explanatory lines while ignoring code and API identifiers."""

    issues: list[tuple[int, str]] = []
    section: str | None = None
    fenced = False
    for line_number, line in enumerate(markdown.splitlines(), 1):
        if line.startswith("## "):
            section = line[3:].strip()
        if line.strip().startswith("```"):
            fenced = not fenced
            continue
        if fenced or section not in RUSSIAN_PROSE_SECTIONS:
            continue
        prose = re.sub(r"`[^`]*`", "", line)
        prose = re.sub(r"https?://\S+", "", prose)
        latin = len(re.findall(r"[A-Za-z]", prose))
        cyrillic = len(re.findall(r"[А-Яа-яЁё]", prose))
        # Names such as FastAPI and SQL are expected. A long line with almost
        # no Cyrillic text is an untranslated explanation, not a code symbol.
        if latin >= 30 and cyrillic < 10:
            issues.append((line_number, line.strip()))
    return issues


def validate(run_solutions: bool, strict_quality: bool = False) -> None:
    errors: list[str] = []
    curriculum = json.loads((CONTENT / "curriculum.json").read_text(encoding="utf-8"))
    taxonomy = [lesson for stage in curriculum["stages"] for lesson in stage["lessons"]]
    if curriculum["lesson_count"] != len(taxonomy):
        fail(errors, "curriculum lesson_count does not match stages")
    for field in ("id", "slug", "number"):
        counts = Counter(str(item[field]) for item in taxonomy)
        for value, count in counts.items():
            if count > 1:
                fail(errors, f"duplicate taxonomy {field}: {value}")
    expected_bundles = {item["id"]: (item.get("implementation_slug"), item["content_status"]) for item in taxonomy}
    bundles = {}
    for item in taxonomy:
        if item["content_status"] not in {"planned", "complete"}:
            fail(errors, f"invalid publication status: {item['number']}")
        if item["priority"] in {"P0", "P1"} and item["content_status"] != "complete":
            fail(errors, f"P0/P1 taxonomy record is not complete: {item['number']}")
        if not item.get("implementation_slug"):
            fail(errors, f"taxonomy record has no implementation_slug: {item['number']}")

    practice_path = CONTENT / "practice_banks.json"
    if not practice_path.exists():
        fail(errors, "practice_banks.json is missing")
    else:
        banks = json.loads(practice_path.read_text(encoding="utf-8"))
        # Standard-library-only integrity check; does not start SQL or Docker.
        sys.path.insert(0, str(ROOT))
        from sql_runner.app.datasets import validate_bank
        try:
            validate_bank(banks)
        except (ValueError, OSError, KeyError) as exc:
            fail(errors, f"SQL dataset integrity: {exc}")
        minimums = {
            "python_prediction": 40,
            "sql": 48,
            "testing": 12,
            "operations": 15,
            "debugging": 59,
            "architecture": 20,
        }
        for name, minimum in minimums.items():
            if len(banks.get(name, [])) < minimum:
                fail(errors, f"practice bank {name}: expected {minimum}, got {len(banks.get(name, []))}")
        sql_categories = Counter(item["category"] for item in banks.get("sql", []))
        expected_sql = {
            "basic": 8,
            "aggregation": 8,
            "join": 10,
            "subquery": 6,
            "window": 6,
            "postgresql_reasoning": 10,
        }
        for category, minimum in expected_sql.items():
            if sql_categories[category] < minimum:
                fail(errors, f"SQL category {category}: expected {minimum}, got {sql_categories[category]}")

    sets_path = CONTENT / "interview_sets.json"
    if not sets_path.exists():
        fail(errors, "interview_sets.json is missing")
    else:
        interview_sets = json.loads(sets_path.read_text(encoding="utf-8"))["sets"]
        if len(interview_sets) < 20:
            fail(errors, f"expected 20 interview sets, got {len(interview_sets)}")
        full = next((item for item in interview_sets if item["slug"] == "full-junior-backend"), None)
        if not full or len(full.get("question_ids", [])) != 25:
            fail(errors, "Full Junior Interview must contain 25 curated questions")

    metadata_paths = sorted(CONTENT.glob("*/*/metadata.json"))
    published = 0
    tasks: list[Path] = []
    ai_bundles: list[tuple[dict, Path]] = []
    ai_examples: list[tuple[str, str]] = []
    published_orders: dict[int, str] = {}
    ai_orders: dict[int, str] = {}
    seen_slugs: set[str] = set()
    seen_ids: set[str] = set()
    seen_example_sources: dict[str, str] = {}
    for metadata_path in metadata_paths:
        directory = metadata_path.parent
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            fail(errors, f"invalid JSON {metadata_path}: {exc}")
            continue
        is_ai = (
            str(metadata.get("id", "")).startswith("ai-engineering.")
            or "ai-engineering" in metadata.get("tracks", [])
            or directory.parent.name.startswith("ai-stage-")
        )
        if is_ai:
            ai_bundles.append((metadata, directory))
            order = metadata.get("order")
            if not isinstance(order, int) or order < 1000 or order in ai_orders:
                fail(errors, f"{directory.name}: invalid or duplicate AI order {order}")
            else:
                ai_orders[order] = directory.name
        else:
            published_orders[metadata.get("order")] = directory.name
        missing = REQUIRED_METADATA - metadata.keys() if is_ai or metadata.get("generated_by") else set()
        if missing:
            fail(errors, f"{metadata_path}: missing {sorted(missing)}")
        slug = metadata.get("slug")
        if slug in seen_slugs:
            fail(errors, f"duplicate published/legacy slug: {slug}")
        seen_slugs.add(slug)
        lesson_id = metadata.get("id")
        if not is_ai and metadata.get("content_status") != "archived":
            if lesson_id in bundles:
                fail(errors, f"duplicate backend bundle: {lesson_id}")
            bundles[lesson_id] = (slug, metadata.get("content_status"))
            if directory.name != slug or bundles[lesson_id] != expected_bundles.get(lesson_id):
                fail(errors, f"backend bundle differs from curriculum (slug or status): {directory}")
        if lesson_id and metadata.get("content_status") == "complete":
            if lesson_id in seen_ids:
                fail(errors, f"duplicate published id: {lesson_id}")
            seen_ids.add(lesson_id)
        if metadata.get("content_status", "complete") != "complete":
            continue
        published += 1
        lesson_path = directory / "lesson.md"
        if not lesson_path.exists():
            fail(errors, f"published lesson has no Markdown: {directory}")
            continue
        markdown = lesson_path.read_text(encoding="utf-8")
        for marker in PLACEHOLDERS:
            if marker in markdown:
                fail(errors, f"placeholder in published lesson {slug}: {marker}")
        for marker in BOILERPLATE:
            if marker in markdown:
                fail(errors, f"generic boilerplate in published lesson {slug}: {marker}")
        for line_number, line in english_only_prose(markdown):
            fail(errors, f"{slug}: английский учебный текст в строке {line_number}: {line}")
        if is_ai or metadata.get("generated_by"):
            for heading in REQUIRED_HEADINGS:
                if heading not in markdown:
                    fail(errors, f"{slug}: missing heading {heading}")
        if is_ai and "### Краткий конспект" not in markdown:
            fail(errors, f"{slug}: no reusable revision notes")
        if metadata.get("generated_by"):
            for subheading in ("### Что это", "### Как работает", "### Важный нюанс / ограничение", "### Обязательно"):
                if subheading not in markdown:
                    fail(errors, f"{slug}: missing educational block {subheading}")
        example_section = re.search(
            r"^## Примеры кода\n+(.*?)(?=^## |\Z)",
            markdown,
            re.MULTILINE | re.DOTALL,
        )
        if not example_section:
            fail(errors, f"{slug}: раздел «Примеры кода» пуст")
        else:
            blocks = re.findall(r"```([^\n]*)\n(.*?)```", example_section.group(1), re.DOTALL)
            if not blocks:
                fail(errors, f"{slug}: в разделе «Примеры кода» нет блока кода")
            else:
                normalized_blocks = []
                for language, source in blocks:
                    if language.strip().lower() in {"python", "py"}:
                        if is_ai:
                            ai_examples.append((slug, source))
                        try:
                            compile(source, f"<{slug}:Примеры кода>", "exec")
                        except SyntaxError as exc:
                            fail(errors, f"{slug}: некорректный пример Python: {exc.msg} at line {exc.lineno}")
                    normalized_source = re.sub(r"\s+", " ", source).strip()
                    normalized_blocks.append(f"{language.strip()}\n{normalized_source}")
                signature = "\n---\n".join(normalized_blocks)
                duplicate = seen_example_sources.get(signature)
                if duplicate:
                    fail(errors, f"повторяющиеся примеры кода в {duplicate} и {slug}")
                else:
                    seen_example_sources[signature] = slug
        interview_path = directory / "interview.json"
        if not interview_path.exists():
            fail(errors, f"published lesson has no interview rubric: {slug}")
        else:
            try:
                questions = json.loads(interview_path.read_text(encoding="utf-8"))
                if not questions or any(not item.get("question") or not item.get("answer") for item in questions):
                    fail(errors, f"invalid interview questions: {slug}")
                for item in questions:
                    if not item.get("short_answer") or not item.get("junior_answer") or not item.get("follow_up_answer"):
                        fail(errors, f"interview answer levels are incomplete: {slug}")
            except json.JSONDecodeError as exc:
                fail(errors, f"invalid interview JSON {slug}: {exc}")
        if metadata.get("has_task"):
            tasks.append(directory)
            for expected in (directory / "starter" / "main.py", directory / "solution" / "main.py", directory / "tests" / "test_main.py"):
                if not expected.exists():
                    fail(errors, f"task {slug} missing {expected.relative_to(directory)}")

    for lesson_id in sorted(expected_bundles.keys() - bundles.keys()):
        fail(errors, f"missing backend bundle: {lesson_id}")
    errors.extend(validate_ai(CONTENT, ai_bundles, taxonomy))
    for order in ai_orders.keys() & published_orders.keys():
        fail(errors, f"{ai_orders[order]}: AI order overlaps {published_orders[order]}")
    if published < 350:
        fail(errors, f"expected at least 350 complete P0/P1 lessons, got {published}")
    if len(tasks) < 60:
        fail(errors, f"expected at least 60 executable tasks, got {len(tasks)}")

    quality = audit(CONTENT)
    policy = json.loads((CONTENT / "curation-policy.json").read_text(encoding="utf-8"))
    legacy_debt = set(policy["legacy_debt"])
    for record in quality:
        if not record["reviewed"] and record["id"] not in legacy_debt:
            fail(errors, f"{record['slug']}: new Stage 8+ publication requires a reviewed bundle")
        if record["reviewed"] and record["id"] in legacy_debt:
            fail(errors, f"{record['slug']}: remove reviewed lesson from legacy_debt")
    pending = sum(not record["reviewed"] for record in quality)
    for record in quality:
        for issue in record["issues"]:
            if record["reviewed"] or strict_quality or issue["code"].startswith("answer-"):
                fail(errors, f"{record['slug']}: {issue['code']}: {issue['detail']}")
    if strict_quality and pending:
        fail(errors, f"{pending} lessons still require substantive review")
    if pending:
        print(f"Quality audit: {pending} Stage 8+ legacy lessons await review; use --audit-dir for all findings or --strict-quality to fail on debt")

    if run_solutions and not errors:
        for slug, source in ai_examples:
            with tempfile.TemporaryDirectory(prefix="pythoria-ai-example-") as workspace:
                result = subprocess.run(
                    [sys.executable, "-I", "-c", source], cwd=workspace,
                    env={"PATH": os.environ.get("PATH", "")}, capture_output=True, text=True, timeout=10,
                )
                if result.returncode:
                    fail(errors, f"{slug}: runnable example failed: {result.stderr}")
        guided = [directory for metadata, directory in ai_bundles if not metadata.get("has_task")]
        for directory in tasks + guided:
            with tempfile.TemporaryDirectory(prefix="pythoria-content-") as temporary:
                workspace = Path(temporary)
                for source in (directory / "solution").rglob("*"):
                    if source.is_file():
                        destination = workspace / source.relative_to(directory / "solution")
                        destination.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(source, destination)
                shutil.copytree(directory / "tests", workspace / "tests")
                env = {
                    **os.environ,
                    "PYTHONPATH": str(workspace),
                    "PYTHONDONTWRITEBYTECODE": "1",
                    "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
                }
                result = subprocess.run(
                    [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                    cwd=workspace,
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=20,
                    check=False,
                )
                if result.returncode:
                    fail(errors, f"solution failed for {directory.name}:\n{result.stdout}{result.stderr}")

    if errors:
        print("Content validation failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        raise SystemExit(1)
    if ai_bundles:
        release = json.loads((CONTENT / "ai_curriculum.json").read_text(encoding="utf-8"))["release"]
        print(f"AI {release}: {len(ai_bundles)} published lessons, {sum(meta['has_task'] for meta, _ in ai_bundles)} graded labs")
    print(f"Content validation passed: {len(taxonomy)} taxonomy records, {published} published lessons, {len(tasks)} executable tasks")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-solutions", action="store_true")
    parser.add_argument("--strict-quality", action="store_true", help="Also fail on legacy editorial debt")
    parser.add_argument("--audit-dir", type=Path, help="Write deterministic findings for every published Stage 8+ lesson")
    args = parser.parse_args()
    if args.audit_dir:
        write_audit(CONTENT, args.audit_dir)
    validate(args.run_solutions, args.strict_quality)


if __name__ == "__main__":
    main()
