"""Run from the repository root with python -m tests.browser_flow."""

import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from app import create_app

with tempfile.TemporaryDirectory() as directory, sync_playwright() as p:
    server = make_server(
        "127.0.0.1", 0, create_app({"DEMO": True, "DATA_DIR": directory})
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()

    b = p.chromium.launch(channel="chrome", headless=True)
    errors = []

    def make(name, w, h):
        t = b.new_page(viewport={"width": w, "height": h}, reduced_motion="reduce")
        t.set_default_timeout(9000)
        t.on("pageerror", lambda e: errors.append(str(e)))
        t.goto(f"http://127.0.0.1:{server.server_port}/")
        t.locator('[data-val="' + name + '"]').click()
        t.wait_for_selector("#card")
        return t

    def click(t, a, v=None):
        t.locator(
            '[data-act="' + a + '"]' + ("" if v is None else '[data-val="' + v + '"]')
        ).first.click()

    def find(t, n):
        click(t, "search")
        t.fill("input[name=query]", n)
        click(t, "details", n)

    def save(t, n):
        find(t, n)
        with t.expect_response(lambda response: response.url.endswith("/api/state")):
            t.locator("dialog .love").click()
        expect(t.locator("dialog .detail")).not_to_be_visible()
        if t.locator("dialog[open] .empty").count():
            click(t, "close")

    a = make("alex", 390, 844)
    z = make("sam", 1280, 800)
    click(a, "quiz")
    click(a, "style", "Nature")
    click(a, "sample", "Ivy")
    a.get_by_text("Next", exact=True).click()
    a.fill("input[name=family]", "Luna, Hazel")
    a.fill("input[name=likes]", "Ivy, River")
    a.get_by_text("Next", exact=True).click()
    a.fill("input[name=surname]", "North")
    a.get_by_text("Make my deck", exact=True).click()
    expect(a.locator(".name")).not_to_have_text("Luna")

    click(a, "filters")
    a.select_option("select[name=gender]", "Boy")
    a.get_by_text("Apply filters").click()
    expect(a.locator(".type")).to_have_text("Boy")
    click(a, "vote", "pass")
    expect(a.locator("[data-act=undo]")).to_be_enabled()
    click(a, "undo")
    expect(a.locator("[data-act=undo]")).to_be_disabled()
    for n in ["Ivy", "River", "Lily"]:
        save(a, n)
        save(z, n)
    click(z, "page", "matches")
    expect(z.locator(".row")).to_have_count(3)
    click(z, "page", "rank")
    click(z, "down", "0")
    click(z, "saveRank")
    expect(z.locator(".library")).to_contain_text("Waiting")
    a.reload()
    click(a, "page", "rank")
    click(a, "duel")
    click(a, "pair", "new")
    click(a, "pair", "old")
    expect(a.locator("dialog")).not_to_be_visible()
    click(a, "saveRank")
    expect(a.locator(".winner")).to_be_visible()
    click(a, "page", "list")
    click(a, "details", "River")
    expect(a.locator("dialog")).to_contain_text("River North")
    click(a, "close")
    click(a, "page", "discover")
    swiped = a.locator("#card .name").inner_text()
    a.mouse.move(150, 340)
    a.mouse.down()
    a.mouse.move(290, 350, steps=10)
    a.mouse.up()
    expect(a.locator("#card .name")).not_to_have_text(swiped)
    click(a, "page", "list")
    expect(a.locator(".row")).to_have_count(4)
    click(a, "account")
    a.locator("dialog [data-act=sky]").click()
    click(a, "close")
    click(a, "page", "discover")
    click(a, "account")
    click(a, "logout")
    expect(a.locator(".welcome")).to_be_visible()
    assert not errors, errors
    print("Two-profile browser flow passed")
    b.close()
    server.shutdown()
    server.server_close()
