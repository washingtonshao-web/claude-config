"""Behaviour test of kit/page.js: fixtures in fx/ and the map and film starters, real clicks in headless Chrome.

    python test_page_js.py [page.js to test]      default: the page.js beside the kit

Builds a throwaway copy (apply_kit, sample films made with ffmpeg), serves it locally and feeds the page.js under test
in place of the hosted one. One line per check; exit code 1 on a failure. Run it before every deploy of page.js.
"""
import functools, http.server, json, shutil, subprocess, sys, tempfile, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

KIT = Path(__file__).resolve().parents[1]
PAGE_JS = Path(sys.argv[1] if len(sys.argv) > 1 else KIT / "page.js").read_text(encoding="utf-8")
ROOT = Path(tempfile.mkdtemp(prefix="kit-page-test-"))
shutil.copytree(Path(__file__).resolve().parent / "fx", ROOT / "fx")
for name in ("map", "film"):
    (ROOT / name).mkdir()
    shutil.copy2(KIT / "starters" / f"{name}.html", ROOT / name / "index.html")
for page in (ROOT / "fx" / "drawer.html", ROOT / "map" / "index.html", ROOT / "film" / "index.html"):
    subprocess.run([sys.executable, str(KIT / "apply_kit.py"), str(page)], check=True, capture_output=True)
(ROOT / "film" / "media").mkdir()
for i in (1, 2, 3):   # six-second clips with a tone; the browser runs muted
    mp4 = ROOT / "film" / "media" / f"film-{i}.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=12:duration=6", "-f", "lavfi",
                    "-i", f"sine=frequency={300 + i * 100}:duration=6", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "32k", "-shortest", str(mp4)], check=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "2", "-i", str(mp4), "-frames:v", "1", str(mp4.with_suffix(".webp"))], check=True)
bad = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{extra}]" if extra and not cond else ""))
    if not cond:
        bad.append(name)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a, **k):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{srv.server_address[1]}"


def ctx_for(browser, phone=False):
    c = browser.new_context(**(dict(viewport={"width": 440, "height": 760}, is_mobile=True, has_touch=True, device_scale_factor=2)
                               if phone else dict(viewport={"width": 1440, "height": 900})))
    c.route("**/kit/page.js", lambda r: r.fulfill(body=PAGE_JS, content_type="application/javascript"))
    return c


def click_at(page, x, y):
    page.mouse.move(x, y); page.mouse.down(); page.mouse.up()


def touch_drag(page, x, y, dx, dy, steps=8):
    """One finger pressed at (x, y), moved by (dx, dy), lifted: real touch events through CDP."""
    s = page.context.new_cdp_session(page)
    s.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    for i in range(1, steps + 1):
        s.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x + dx * i / steps, "y": y + dy * i / steps}]})
        page.wait_for_timeout(16)
    s.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    s.detach()


def centre(page, sel):
    b = page.locator(sel).first.bounding_box()
    return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2


with sync_playwright() as p:
    br = p.chromium.launch(channel="chrome", args=["--mute-audio"])

    # ---- 1. floating card ----
    c = ctx_for(br); pg = c.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "/fx/card.html"); pg.wait_for_timeout(300)
    h0 = pg.evaluate("history.length")
    pg.click("[data-k-item=a]"); pg.wait_for_timeout(200)
    ok("card: opens and names the item", pg.evaluate("location.hash") == "#a" and pg.is_visible("#card"))
    ok("card: one history entry", pg.evaluate("history.length") == h0 + 1)
    pg.click("[data-k-item=b]"); pg.wait_for_timeout(500)
    ok("card: another mark switches in place", pg.evaluate("location.hash") == "#b" and pg.is_visible("#card") and pg.evaluate("hides") == 0,
       json.dumps(pg.evaluate("[location.hash, hides, opens]")))
    ok("card: switch replaces the entry", pg.evaluate("history.length") == h0 + 1)
    x, y = centre(pg, "#card p")
    click_at(pg, x, y); pg.wait_for_timeout(500)
    ok("card: a click inside keeps it", pg.is_visible("#card"))
    bx, by = centre(pg, "#blank")
    pg.mouse.move(bx, by); pg.mouse.down(); pg.mouse.move(bx + 40, by + 10, steps=4); pg.mouse.up(); pg.wait_for_timeout(500)
    ok("card: a drag outside keeps it", pg.is_visible("#card"))
    pg.mouse.wheel(0, 200); pg.wait_for_timeout(300)
    ok("card: scrolling keeps it", pg.is_visible("#card"))
    pg.mouse.wheel(0, -200); pg.wait_for_timeout(300)
    sy = pg.evaluate("scrollY")
    click_at(pg, bx, by); pg.wait_for_timeout(700)
    ok("card: a click outside closes it", not pg.is_visible("#card") and pg.evaluate("location.hash") == "", pg.evaluate("location.href"))
    ok("card: closing does not move the page", pg.evaluate("scrollY") == sy)
    ok("card: focus returns to the mark", pg.evaluate("document.activeElement && document.activeElement.getAttribute('data-k-item')") == "a")
    pg.go_forward(); pg.wait_for_timeout(400)
    ok("card: Forward reopens", pg.is_visible("#card") and pg.evaluate("location.hash") == "#b")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(500)
    ok("card: Esc closes", not pg.is_visible("#card") and pg.evaluate("location.hash") == "")
    pg.click("[data-k-item=c]"); pg.wait_for_timeout(200)
    pg.go_back(); pg.wait_for_timeout(400)
    ok("card: Back closes and stays on the page", not pg.is_visible("#card") and "/fx/card.html" in pg.url)
    pg.click("[data-k-item=a]"); pg.wait_for_timeout(200)
    pg.fill("#inp", "half a note")
    click_at(pg, bx, by); pg.wait_for_timeout(700)
    ok("card: typed text keeps it open on an outside click", pg.is_visible("#card"))
    pg.click("#x"); pg.wait_for_timeout(400)
    ok("card: its own close button closes", not pg.is_visible("#card"))
    pg.click("[data-k-item=a]"); pg.wait_for_timeout(200)
    pg.evaluate("ctl.close(); ctl.open('b')"); pg.wait_for_timeout(500)
    ok("card: close then open at once ends on the new item", pg.is_visible("#card") and pg.evaluate("location.hash") == "#b" and pg.evaluate("ctl.current") == "b",
       json.dumps(pg.evaluate("[location.hash, ctl.current]")))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(400)
    pg.click("#anchor"); pg.wait_for_timeout(300)
    ok("card: a section anchor is not taken for an item", not pg.is_visible("#card") and pg.evaluate("location.hash") == "#sec")
    pg.goto("about:blank"); pg.goto(BASE + "/fx/card.html#c"); pg.wait_for_timeout(500)
    ok("card: a link that names an item opens it", pg.is_visible("#card") and pg.evaluate("opens.join()") == "c*")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(400)
    ok("card: closing a linked item clears the address and stays", not pg.is_visible("#card") and pg.evaluate("location.hash") == "" and "/fx/card.html" in pg.url)
    ok("card: no page errors", not errs, "; ".join(errs))
    c.close()

    # ---- 2. kit drawer upgrade ----
    c = ctx_for(br); pg = c.new_page()
    pg.goto(BASE + "/fx/drawer.html"); pg.wait_for_timeout(300)
    is_open = "document.getElementById('d1').getAttribute('data-open') === 'true'"
    pg.click("#c1"); pg.wait_for_timeout(300)
    ok("drawer: opens", pg.evaluate(is_open))
    pg.click("#c2"); pg.wait_for_timeout(600)
    ok("drawer: another card swaps and stays open", pg.evaluate(is_open) and pg.evaluate("document.getElementById('dt').textContent") == "c2")
    click_at(pg, 300, 700); pg.wait_for_timeout(700)
    ok("drawer: a click outside closes it", not pg.evaluate(is_open))
    c.close()

    # ---- 3. list panel, DOM markers and canvas regions ----
    c = ctx_for(br); pg = c.new_page()
    pg.goto(BASE + "/fx/panel.html")
    h0 = pg.evaluate("history.length")
    pg.click("#row")
    for sel in (".marker[data-k-item=a]", "#zoom", "header", "a", ".leaflet-popup"):
        pg.click(sel); pg.wait_for_timeout(100)
        ok("panel: keeps selection on " + sel, pg.evaluate("ctl.current") == "a")
    click_at(pg, 60, 90); pg.wait_for_timeout(150)
    ok("panel: same canvas region keeps selection", pg.evaluate("ctl.current") == "a")
    pg.mouse.move(260, 90); pg.mouse.down(); pg.mouse.move(220, 90); pg.mouse.up(); pg.wait_for_timeout(150)
    ok("panel: drag keeps selection", pg.evaluate("ctl.current") == "a")
    pg.click(".marker[data-k-item=b]"); pg.wait_for_timeout(150)
    ok("panel: another marker switches in one entry", pg.evaluate("ctl.current") == "b" and pg.evaluate("history.length") == h0 + 1)
    click_at(pg, 260, 90); pg.wait_for_timeout(300)
    ok("panel: empty canvas restores list and focus", pg.is_visible("#row") and pg.evaluate("document.activeElement.id") == "row")
    pg.go_forward(); pg.wait_for_timeout(250)
    ok("panel: Forward restores switched item", pg.evaluate("ctl.current") == "b")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
    ok("panel: Esc restores list", pg.is_visible("#row"))
    pg.click("#row"); pg.go_back(); pg.wait_for_timeout(250)
    ok("panel: Back restores list", pg.is_visible("#row") and "/fx/panel.html" in pg.url)
    pg.goto(BASE + "/fx/panel.html?stay"); pg.click("#row")
    click_at(pg, 260, 90); pg.wait_for_timeout(250)
    ok("panel: outside none opts out", pg.evaluate("ctl.current") == "a")
    c.close()

    # ---- map starter, desktop ----
    c = ctx_for(br); pg = c.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "/map/index.html", wait_until="networkidle"); pg.wait_for_timeout(1500)
    ok("map: the address is untouched on load", pg.evaluate("location.hash") == "")
    pg.click("#list [data-k-item=nanjing]"); pg.wait_for_timeout(600)
    ok("map: a row opens the detail in the panel", pg.evaluate("location.hash") == "#nanjing" and pg.is_visible("#detail") and not pg.is_visible("#list"))
    pg.evaluate("map.jumpTo({zoom:3})"); pg.wait_for_timeout(800)
    ok("map: selected cluster is lit", pg.locator(".mp-cluster[data-on=true]").count() == 1)
    pg.evaluate("map.jumpTo({zoom:8})"); pg.wait_for_timeout(800)
    ok("map: selection follows zoom to pin", pg.locator("#map [data-k-item=nanjing][data-on=true]").count() == 1)
    click_at(pg, 200, 760); pg.wait_for_timeout(700)
    ok("map: empty map restores list and clears highlight", pg.is_visible("#list") and not pg.locator("#map [data-on]").count())
    pg.click("#list [data-k-item=nanjing]"); pg.wait_for_timeout(600)
    pg.mouse.move(500, 450); pg.mouse.wheel(0, -300); pg.wait_for_timeout(1200)
    h = pg.evaluate("location.hash")
    ok("map: the view joins the address after a zoom", h.startswith("#nanjing@") and h.count("/") == 2, h)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(600)
    ok("map: Esc returns to the list", pg.is_visible("#list") and not pg.is_visible("#detail"))
    pg.goto(BASE + "/map/index.html#chengdu@6.2/30.57/104.07", wait_until="networkidle"); pg.wait_for_timeout(1800)
    z = pg.evaluate("document.querySelector('.maplibregl-map') ? 1 : 0")
    ok("map: a link restores the item and the view", pg.is_visible("#detail") and pg.evaluate("document.getElementById('d-title').textContent") == "成都" and "@6.2/" in pg.evaluate("location.hash"),
       pg.evaluate("location.hash"))
    pg.click("#fold"); pg.wait_for_timeout(300)
    ok("map: the panel folds away", not pg.is_visible("#panel") and pg.is_visible("#unfold"))
    ok("map: no page errors", not errs, "; ".join(errs))
    c.close()

    # ---- 4. map starter, phone sheet ----
    c = ctx_for(br, phone=True); pg = c.new_page()
    pg.goto(BASE + "/map/index.html", wait_until="networkidle"); pg.wait_for_timeout(1500)
    rest = "document.getElementById('panel').getAttribute('data-k-rest')"
    top = "Math.round(document.getElementById('panel').getBoundingClientRect().top)"
    ok("sheet: starts at the peek", pg.evaluate(rest) == "peek" and pg.evaluate(top) >= 760 - 130, str(pg.evaluate(top)))
    pg.touchscreen.tap(220, pg.evaluate(top) + 14); pg.wait_for_timeout(500)
    ok("sheet: a tap on the handle steps to half", pg.evaluate(rest) == "half" and abs(pg.evaluate(top) - 380) < 8, str(pg.evaluate(top)))
    pg.locator("#list [data-k-item]").first.tap(); pg.wait_for_timeout(600)
    ok("sheet: a row opens the detail in the sheet", pg.is_visible("#detail") and pg.evaluate("document.getElementById('panel').getAttribute('data-k-detail')") == "sheet")
    pg.touchscreen.tap(360, 150); pg.wait_for_timeout(800)
    ok("sheet: a tap on the map drops it to the peek and keeps the item", pg.evaluate(rest) == "peek" and pg.evaluate("location.hash") != "", pg.evaluate(rest))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(500)
    seen = []
    for _ in range(3):
        pg.touchscreen.tap(220, pg.evaluate(top) + 14); pg.wait_for_timeout(450); seen.append(pg.evaluate(rest))
    ok("sheet: taps on the handle cycle peek, half, full and back to peek", seen == ["half", "full", "peek"], ",".join(seen))
    pg.touchscreen.tap(220, pg.evaluate(top) + 14); pg.wait_for_timeout(450)
    y0 = pg.evaluate(top) + 14
    touch_drag(pg, 220, y0, 0, 260); pg.wait_for_timeout(500)
    ok("sheet: a drag down from half reaches the peek", pg.evaluate(rest) == "peek", pg.evaluate(rest))
    rows = "(() => { const b = document.getElementById('body').getBoundingClientRect(); return [...document.querySelectorAll('#list [data-k-item]')].filter(e => { const r = e.getBoundingClientRect(); return r.top >= b.top - 1 && r.bottom <= Math.min(b.bottom, innerHeight) + 1; }).length; })()"
    pg.touchscreen.tap(220, pg.evaluate(top) + 14); pg.wait_for_timeout(450)
    ok("sheet: half shows at least three rows", pg.evaluate(rows) >= 3, str(pg.evaluate(rows)))
    pg.evaluate("document.querySelector('.mp-panel__head h1').style.height = '330px'"); pg.evaluate("sheet.to('half')"); pg.wait_for_timeout(450)
    ok("sheet: a tall head makes half grow, still three rows", pg.evaluate(rows) >= 3, str(pg.evaluate(rows)))
    pg.evaluate("document.querySelector('.mp-panel__head h1').style.height = ''"); pg.evaluate("sheet.to('half')"); pg.wait_for_timeout(450)
    pg.touchscreen.tap(360, 150); pg.wait_for_timeout(800)
    ok("sheet: a tap on the map drops the list from half to the peek", pg.evaluate(rest) == "peek", pg.evaluate(rest))
    pg.evaluate("sheet.to('full')"); pg.wait_for_timeout(400)
    touch_drag(pg, 200, 54, 60, 0); pg.wait_for_timeout(500)
    ok("sheet: a pan on the map drops it from full to the peek", pg.evaluate(rest) == "peek", pg.evaluate(rest))
    pg.evaluate("sheet.to('half')"); pg.evaluate("map.jumpTo({ center: [104.07, 30.57], zoom: 7, padding: { top: 0, left: 0, right: 0, bottom: 400 } })"); pg.wait_for_timeout(900)
    pin = pg.evaluate("(() => { const e = [...document.querySelectorAll('#map [data-k-item]')].find(m => { const r = m.getBoundingClientRect(); return r.top > 56 && r.bottom < document.getElementById('panel').getBoundingClientRect().top - 4 && r.left > 0 && r.right < innerWidth; }); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
    if pin:
        pg.touchscreen.tap(*pin); pg.wait_for_timeout(800)
        ok("sheet: a tap on a marker opens the item at the same height", pg.evaluate(rest) == "half" and pg.evaluate("location.hash") != "", pg.evaluate(rest))
    else:
        print("SKIP sheet: no marker above the half sheet to tap")
    c.close()

    # ---- 5. film starter ----
    c = ctx_for(br); pg = c.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "/film/index.html", wait_until="networkidle"); pg.wait_for_timeout(500)
    pg.mouse.wheel(0, 300); pg.wait_for_timeout(1200)
    sy = pg.evaluate("scrollY")
    pg.locator(".fm-tile").nth(1).click(); pg.wait_for_timeout(1500)
    sy = pg.evaluate("scrollY")
    pg.mouse.move(700, 400); pg.mouse.wheel(0, 400); pg.wait_for_timeout(600)
    ok("film: the wheel over the player does not move the page", pg.evaluate("scrollY") == sy)
    v = pg.evaluate("(() => { const v = document.querySelector('.k-theater video'), r = v.getBoundingClientRect(); return { w: r.width, h: r.height, playing: !v.paused, t: v.currentTime, hash: location.hash }; })()")
    ok("film: a tile plays in the full window", v["w"] == 1440 and v["h"] == 900 and v["playing"] and v["t"] > 0 and v["hash"] == "#watch=film-2", json.dumps(v))
    pg.wait_for_timeout(3400)
    ok("film: the title bar fades while playing", pg.evaluate("document.querySelector('.k-theater').classList.contains('k-theater--idle')"))
    pg.evaluate("(() => { const v = document.querySelector('.k-theater video'); v.currentTime = v.duration - 0.3; })()"); 
    try: pg.wait_for_selector(".k-theater__next", state="visible", timeout=12000)
    except Exception: pass
    ok("film: the next film is offered at the end", pg.is_visible(".k-theater__next"))
    pg.click(".k-theater__next"); pg.wait_for_timeout(1200)
    ok("film: next plays in place", pg.evaluate("location.hash") == "#watch=film-3" and pg.evaluate("!document.querySelector('.k-theater video').paused"))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(600)
    ok("film: Esc returns to the page where it was", not pg.is_visible(".k-theater") and pg.evaluate("scrollY") == sy and pg.evaluate("location.hash") == "",
       json.dumps(pg.evaluate("[scrollY, location.hash]")))
    pg.goto(BASE + "/film/index.html#watch=film-1", wait_until="networkidle"); pg.wait_for_timeout(900)
    ok("film: a link opens the player paused", pg.is_visible(".k-theater") and pg.evaluate("document.querySelector('.k-theater video').paused"))
    pg.click(".k-theater__back"); pg.wait_for_timeout(500)
    ok("film: the back arrow closes", not pg.is_visible(".k-theater"))
    ok("film: no page errors", not errs, "; ".join(errs))
    c.close()
    # ---- measured rules, in the same browser with the same test media ----
    scripts = KIT.parent / "skills" / "shared" / "design" / "scripts"
    if (scripts / "page_check.py").exists():
        sys.path.insert(0, str(scripts))
        import page_check as pc
        from types import SimpleNamespace
        args = SimpleNamespace(open=None, detail=None, map=None)
        for view in ("desktop", "phone"):
            c = ctx_for(br, phone=view == "phone"); pg = c.new_page()
            cases = [("film-drawer.html", True), ("film-drawer.html?poster", False), ("film-drawer.html?loop", False),
                     ("film-report.html", True), ("film-report.html?preview", False), ("film-report.html?tutorial", False)]
            for path, small in cases:
                pg.goto(BASE + "/fx/" + path)
                rep, out = pc.Report(), {}
                pc.probe_films(pg, view, args, rep, out, "page", pc.time.monotonic() + 4.5)
                pc.items(pg, view, args, rep, pg.evaluate(pc.META)["type"], out)
                videos = out.get("videos", [])
                valid = [f["id"] for f in rep.fails] == (["video-small"] if small else [])
                if small:
                    valid &= bool(videos and videos[0]["w"] == 360)
                elif path.endswith(("poster", "preview")):
                    valid &= bool(videos and videos[0]["w"] == pg.viewport_size["width"])
                ok("checker: " + view + " " + path, valid, (out, rep.fails, rep.notes))
            if view == "desktop":
                for mode, fail, warn in [("", [], []), ("dark", ["map-lit"], []), ("canvas", [], []),
                                         ("stay", [], ["panel-stays"]), ("hide", [], ["panel-hidden"])]:
                    pg.goto(BASE + "/fx/panel.html?" + mode)
                    rep, out = pc.Report(), {}
                    pc.check_map(pg, view, args, rep, out)
                    pc.items(pg, view, args, rep, "map", out)
                    valid = [f["id"] for f in rep.fails] == fail and [w["id"] for w in rep.warns] == warn
                    valid &= any("canvas" in n for n in rep.notes) if mode == "canvas" else "lit" in out
                    ok("checker: map " + (mode or "lit"), valid, (out, rep.fails, rep.warns, rep.notes))
            c.close()
    br.close()

if (scripts / "page_check.py").exists():
    # Exercise the type dispatch too. A large main film must not mask its tiny neighbour.
    for path in ("film-report.html?film", "film-drawer.html?markers"):
        args = SimpleNamespace(target=BASE + "/fx/" + path, open=None, detail=None, map=None, views="desktop",
                               page_js=sys.argv[1] if len(sys.argv) > 1 else KIT / "page.js", storage=[], login=False,
                               wait=150, click=[], type=None, shots=None)
        result = pc.run(args)
        ok("checker: " + path, [f["id"] for f in result["fails"]] == ["video-small"], result)

srv.shutdown()
shutil.rmtree(ROOT, ignore_errors=True)
print(f"\n{'ALL PASS' if not bad else str(len(bad)) + ' FAILED: ' + '; '.join(bad)}")
sys.exit(1 if bad else 0)
