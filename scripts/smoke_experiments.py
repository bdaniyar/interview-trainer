"""Exercise Learn offline after each page loads. Use a disposable local Pythoria stack."""

import argparse
import os
import re
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

SLUGS = (
    "copying", "mutable-default-arguments", "gather",
    "s10-left-join", "s16-add-flush-commit-and-refresh", "s20-idempotency",
    "ai02-context-window-budget", "ai06-cosine-similarity",
    "ai06-chunking-and-provenance", "ai06-hybrid-and-rerank",
    "ai06-plain-python-rag", "ai09-checkpoint-persistence",
)
SCREENS = ((1440, 960, "dark"), (320, 740, "light"), (390, 844, "dark"))


def fits(lab):
    overflow = lab.evaluate("""el => [...el.querySelectorAll('.lab-body, .lab-input, .lab-scene, .lab-toolbar, .lab-dialog')]
        .filter(n => n.clientWidth && n.scrollWidth > n.clientWidth + 1).map(n => n.className)""")
    assert not overflow, overflow


def change_input(slug, lab, activate):
    if slug == "copying":
        lab.get_by_label("Связать b").select_option("deep")
    elif slug == "mutable-default-arguments":
        lab.get_by_label("Значение bucket").select_option("None")
    elif slug == "gather":
        lab.get_by_role("slider", name="Доставка", exact=True).press("End")
    elif slug == "s10-left-join":
        lab.get_by_label("Где фильтровать").select_option("where")
        activate(lab.get_by_role("button", name=re.compile("Добавить покупателя")))
    elif slug == "s16-add-flush-commit-and-refresh":
        lab.get_by_label("Завершение в A").select_option("rollback")
    elif slug == "s20-idempotency":
        lab.get_by_label("Ключ повтора").select_option("k5")
    elif slug == "ai02-context-window-budget":
        lab.get_by_label("Окно", exact=True).press("Home")
    elif slug == "ai06-cosine-similarity":
        lab.get_by_role("button", name=re.compile("Вектор q")).press("ArrowUp")
        activate(lab.get_by_role("button", name="d = (0, 0)"))
    elif slug == "ai06-chunking-and-provenance":
        lab.get_by_label("Текст", exact=True).fill("Зал 🌍 открыт")
        lab.get_by_label("Перекрытие", exact=True).press("ArrowRight")
    elif slug == "ai06-hybrid-and-rerank":
        activate(lab.get_by_role("button", name="Расширить выдачу"))
        lab.get_by_label("K", exact=True).press("Home")
    elif slug == "ai06-plain-python-rag":
        lab.get_by_label("Условия поиска").select_option("denied")
    elif slug == "ai09-checkpoint-persistence":
        lab.get_by_label("Второй процесс").select_option("U")


def exercise(page, ui, slug, size, screenshots):
    width, height, theme = size
    touch = width < 500
    page.add_init_script(f"localStorage.setItem('pythoria-theme', '{theme}')")
    # The existing editor lazy-loads a local worker. Wait for its boot and for
    # the initial draft save before isolating the simulation from the network.
    with page.expect_event("requestfinished", predicate=lambda r: "/assets/editor.worker" in r.url):
        with page.expect_response(lambda r: r.url.endswith("/api/sql/sessions") if slug == "s10-left-join"
                                  else r.url.endswith(f"/lessons/{slug}/files") and r.request.method == "PUT") as ready:
            page.goto(f"{ui}/?lesson={slug}")
        assert ready.value.ok, (slug, ready.value.status)
    lab = page.locator(".experiment")
    toggle = lab.locator(".lab-toggle")
    expect(toggle).to_have_attribute("aria-expanded", "false")
    expect(page.locator(f".course-app.{theme}")).to_be_visible()
    if slug == "s10-left-join":
        expect(page.locator(".sql-footer")).to_contain_text("сессия активна", timeout=30000)
    page.wait_for_load_state("networkidle")
    requests = []
    page.on("request", lambda req: requests.append(req.method) if req.resource_type in ("fetch", "xhr") else None)
    page.context.set_offline(True)

    def activate(locator):
        if touch:
            locator.tap()
        else:
            locator.press("Enter")

    activate(toggle)
    expect(lab.locator(".lab-result")).to_have_count(0)
    run = lab.get_by_role("button", name="Выполнить")
    step = lab.get_by_role("button", name="Следующий шаг")
    expect(run).to_be_disabled()
    expect(step).to_be_disabled()
    fits(lab)
    expand = lab.get_by_role("button", name="Развернуть")
    activate(expand)
    dialog = lab.get_by_role("dialog")
    expect(dialog).to_be_visible()
    fits(lab)
    first = lab.get_by_role("radio").first
    for shortcut in ("Control+Enter", "Meta+Shift+Enter", "Control+s"):
        first.press(shortcut)
    expect(run).to_be_disabled()
    if touch:
        first.tap()
    else:
        first.press("Space")
    activate(step)
    expect(lab).to_have_attribute("data-step", "1")
    expect(lab.locator(".lab-result")).to_have_count(0)
    fits(lab)
    activate(run)
    expect(lab.locator(".lab-report")).to_be_focused()
    expect(lab.locator(".lab-result")).to_be_visible()
    fits(lab)
    if width == 390:
        change_input(slug, lab, activate)
        expect(run).to_be_disabled()
        expect(lab.locator(".lab-result")).to_have_count(0)
        fits(lab)
        last = lab.get_by_role("radio").last
        if touch:
            last.tap()
        else:
            last.press("Space")
        for _ in range(12):
            activate(step)
            fits(lab)
            if lab.locator(".lab-result").count():
                break
        expect(lab.locator(".lab-result")).to_be_visible()
    if screenshots:
        # Document the full dialog at the same width after testing the real viewport.
        page.set_viewport_size({"width": width, "height": 2000})
        dialog.screenshot(path=screenshots / f"{slug}-{width}.png")
        page.set_viewport_size({"width": width, "height": height})
    activate(lab.get_by_role("button", name="Сбросить"))
    expect(run).to_be_disabled()
    expect(lab.locator(".lab-result")).to_have_count(0)
    expect(lab.locator("input[type=radio]:checked")).to_have_count(0)
    page.keyboard.press("Escape")
    expect(expand).to_be_focused()
    activate(page.locator(".lesson-mode-switch button").last)
    expect(lab).to_have_count(0)
    activate(page.locator(".lesson-mode-switch button").first)
    expect(toggle).to_have_attribute("aria-expanded", "false")
    assert not requests, (slug, requests)
    page.context.set_offline(False)
    # The adjacent lesson would claim a new SQL session. Switch tracks and
    # wait for the original workspace to release its lease before closing.
    if slug == "s10-left-join":
        with page.expect_response(lambda r: "/api/sql/sessions/" in r.url and r.request.method == "DELETE") as release:
            page.get_by_label("Учебный трек").select_option("ai-engineering")
        assert release.value.status == 204
        expect(page.locator(".sql-workspace")).to_have_count(0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ui", required=True, help="Loopback URL of a disposable stack")
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    if urlparse(args.ui).hostname not in ("localhost", "127.0.0.1", "::1"):
        parser.error("Use a local disposable environment")
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("SQL_TEST_CHROME"))
        for size in SCREENS:
            width, height, theme = size
            for slug in SLUGS:
                page = browser.new_page(viewport={"width": width, "height": height},
                                        has_touch=width < 500, reduced_motion="reduce")
                errors = []
                page.on("pageerror", lambda err: errors.append(str(err)))
                try:
                    exercise(page, args.ui.rstrip("/"), slug, size, args.screenshots)
                    assert not errors, errors
                    print(width, theme, slug, "ok", flush=True)
                finally:
                    page.context.close()
        browser.close()


if __name__ == "__main__":
    main()
