"""Opens the dashboard in a headless browser and checks it against the SQL/notebook numbers."""
import pathlib, sys
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / "dashboard" / "index.html").as_uri()
out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else root / "docs"
errors = []
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1200, "height": 900}, color_scheme="light")
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_selector("#tiles .tile")
    tiles = pg.eval_on_selector_all("#tiles .tile .v", "els => els.map(e => e.textContent)")
    assert tiles == ["38", "56%", "8.8%", "2.7"], tiles
    ret = pg.evaluate("""() => [3,6,12,24].map(k => { const r = window.__aegir.retentionAt(window.__aegir.joinersFor(window.__aegir.M, 'all'), k); return +r.pct.toFixed(1) })""")
    assert ret == [88.8, 78.9, 56.0, 34.0], ret
    churn = pg.evaluate("""() => { const a = window.__aegir, cy = a.churnByYear(a.monthly(a.M)); return Object.values(cy).map(v => +(100*v.stopped/v.risk).toFixed(2)) }""")
    assert churn == [4.49, 5.11, 4.72, 8.81], churn
    need = pg.evaluate("() => +window.__aegir.joinsNeeded(0.05, 35, 45, 4).toFixed(1)")
    assert need == 4.4, need
    pg.screenshot(path=str(out / "dashboard_light.png"), full_page=True)

    # filter: one age band
    pg.click("[data-age='13-15']")
    t2 = pg.eval_on_selector_all("#tiles .tile .v", "els => els.map(e => e.textContent)")
    assert t2[0] != "38", t2
    pg.select_option("#joinYear", "2024")
    pg.wait_for_timeout(100)
    # reset
    pg.click("#reset")
    assert pg.eval_on_selector_all("#tiles .tile .v", "els => els.map(e => e.textContent)") == tiles
    # scenario presets and slider
    pg.click("text=2026 pace")
    ans = pg.inner_text("#answer")
    assert "Short by" in ans, ans
    pg.click("text=Plan to hit 45")
    ans = pg.inner_text("#answer")
    assert "On track" in ans, ans
    # hover tooltip appears on the line chart
    pg.locator("#c-members svg").scroll_into_view_if_needed()
    box = pg.locator("#c-members svg").bounding_box()
    pg.mouse.move(box["x"] + box["width"] * 0.45, box["y"] + 100)
    pg.mouse.move(box["x"] + box["width"] * 0.5, box["y"] + 110)
    assert pg.is_visible("#tip")
    # table views exist for every card
    assert pg.locator("details.tbl").count() == 8, pg.locator("details.tbl").count()
    # dark mode and mobile
    pg.emulate_media(color_scheme="dark"); pg.screenshot(path=str(out / "dashboard_dark.png"), full_page=True)
    m = b.new_page(viewport={"width": 390, "height": 800}); m.on("pageerror", lambda e: errors.append(str(e))); m.goto(url)
    m.screenshot(path=str(out / "dashboard_mobile.png"), full_page=True)
    overflow = m.evaluate("() => document.documentElement.scrollWidth > innerWidth + 1")
    assert not overflow, "horizontal overflow on mobile"
    b.close()
assert not errors, errors
print("dashboard checks passed")
