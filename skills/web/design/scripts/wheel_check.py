#!/usr/bin/env python3
"""Measured wheel test for any page with a map (design skill, maps.md "Interaction"). Desktop, 1440x900, real wheel input.

    python wheel_check.py <page.html | URL> [--login] [--map CSS] [--panel CSS] [--click SELECTOR ...]
                          [--storage KEY=VALUE] [--wait MS] [--diagnose] [--shots DIR]

--click opens the map first when it sits behind a tab or a button (a Playwright selector, e.g. "text=疆域地图").

What it checks, in the reader's order:
  zoom     the wheel over the map zooms it at once: no click, no Ctrl, and the page does not move
  escape   wheel-down over the map ends up scrolling the page (the page is never trapped), when the page scrolls
  panel    a side panel scrolled to its end hands the wheel to the page
  return   with the page scrolled down and the map cut off at the top, wheel-up brings the map back first

Zooming is detected from the picture (the middle of the map changes), so it works for MapLibre, Leaflet and hand-made
SVG or canvas maps alike. One JSON line on stdout; exit code 1 when a check fails. --diagnose adds, after a failed
zoom check, whether a click or Ctrl makes the wheel work (it clicks the map, so it runs last).
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import time
from pathlib import Path

FIND_MAP = r"""
(sel) => {
  const vis = (e) => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width >= 280 && r.height >= 220 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0.05; };
  let c = sel ? [...document.querySelectorAll(sel)] : [...document.querySelectorAll('.maplibregl-map,.mapboxgl-map,.leaflet-container,[data-k-map]')];
  c = c.filter(vis);
  if (!c.length && !sel) {
    c = [...document.querySelectorAll('[id*=map i],[class*=map i],[id*=atlas i],[class*=atlas i]')]
      .filter(e => vis(e) && e.querySelector('canvas,svg') && !e.querySelector('[id*=map i] [id*=map i]'));
  }
  if (!c.length) return null;
  const area = (e) => { const r = e.getBoundingClientRect(); return r.width * r.height; };
  c.sort((a, b) => area(b) - area(a));
  const el = c[0];
  el.setAttribute('data-wheel-check', 'map');
  return { n: c.length, tag: el.tagName.toLowerCase(), id: el.id, cls: (el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className || '').toString().slice(0, 80) };
}
"""

STATE = r"""
() => {
  const el = document.querySelector('[data-wheel-check=map]'); const r = el.getBoundingClientRect();
  const se = document.scrollingElement || document.documentElement;
  const hid = getComputedStyle(document.documentElement).overflowY === 'hidden' || getComputedStyle(document.body).overflowY === 'hidden';
  return { x: r.left, y: r.top, w: r.width, h: r.height, scrollY: window.scrollY, vh: innerHeight, vw: innerWidth,
           pageScrolls: !hid && se.scrollHeight > innerHeight + 40, pageH: se.scrollHeight };
}
"""

TOP_INSET = r"""
() => {
  let n = document.elementFromPoint(Math.round(innerWidth / 2), 2);
  for (; n && n !== document.body && n !== document.documentElement; n = n.parentElement) {
    const p = getComputedStyle(n).position;
    if (p === 'fixed' || p === 'sticky') return Math.max(0, Math.round(n.getBoundingClientRect().bottom));
  }
  return 0;
}
"""

FIND_PANEL = r"""
(sel) => {
  const map = document.querySelector('[data-wheel-check=map]').getBoundingClientRect();
  let c = sel ? [...document.querySelectorAll(sel)] : [...document.querySelectorAll('body *')];
  c = c.filter(e => {
    const s = getComputedStyle(e); if (!/(auto|scroll)/.test(s.overflowY) || s.visibility === 'hidden') return false;
    if (e.scrollHeight <= e.clientHeight + 40) return false;
    const r = e.getBoundingClientRect(); if (r.height < 180 || r.width < 160 || r.width > 620) return false;
    if (r.bottom < 0 || r.top > innerHeight) return false;
    const ov = Math.min(r.bottom, map.bottom) - Math.max(r.top, map.top);
    return sel ? true : ov > Math.min(r.height, map.height) * 0.5;
  });
  if (!c.length) return null;
  c.sort((a, b) => b.getBoundingClientRect().height * b.getBoundingClientRect().width - a.getBoundingClientRect().height * a.getBoundingClientRect().width);
  const el = c[0]; el.setAttribute('data-wheel-check', 'panel');
  const r = el.getBoundingClientRect();
  return { x: r.left, y: r.top, w: r.width, h: r.height, id: el.id, cls: (el.className || '').toString().slice(0, 60),
           overscroll: getComputedStyle(el).overscrollBehaviorY };
}
"""


def changed(a: bytes, b: bytes) -> float:
    """Share of pixels that differ clearly between two PNG screenshots of the same clip."""
    from PIL import Image, ImageChops
    ia, ib = Image.open(io.BytesIO(a)).convert("RGB"), Image.open(io.BytesIO(b)).convert("RGB")
    if ia.size != ib.size:   # the page moved a pixel between the two shots: compare the part both have
        w, h = min(ia.size[0], ib.size[0]), min(ia.size[1], ib.size[1])
        ia, ib = ia.crop((0, 0, w, h)), ib.crop((0, 0, w, h))
    diff = ImageChops.difference(ia, ib).convert("L").point(lambda v: 255 if v > 22 else 0)
    hist = diff.histogram()
    return hist[255] / float(ia.size[0] * ia.size[1])


class Check:
    def __init__(self, page, wait: int):
        self.page, self.wait = page, wait

    def st(self) -> dict:
        return self.page.evaluate(STATE)

    def clip(self) -> bytes:
        s = self.st()
        top, bottom = max(s["y"], 0), min(s["y"] + s["h"], s["vh"])
        left, right = max(s["x"], 0), min(s["x"] + s["w"], s["vw"])
        w, h = right - left, bottom - top
        if w < 80 or h < 80:
            return b""
        box = {"x": left + w * 0.2, "y": top + h * 0.2, "width": w * 0.6, "height": h * 0.6}
        return self.page.screenshot(clip=box)

    def centre(self) -> tuple[float, float]:
        s = self.st()
        top, bottom = max(s["y"], 0), min(s["y"] + s["h"], s["vh"])
        left, right = max(s["x"], 0), min(s["x"] + s["w"], s["vw"])
        return (left + right) / 2 + 3, (top + bottom) / 2 + 3

    def hover(self, x: float, y: float) -> None:
        self.page.mouse.move(x - 9, y - 7)
        self.page.mouse.move(x, y, steps=4)

    def notches(self, n: int, dy: int, gap: float = 0.09) -> None:
        for _ in range(n):
            self.page.mouse.wheel(0, dy)
            time.sleep(gap)

    def noise(self) -> float:
        a = self.clip(); time.sleep(0.45); b = self.clip()
        return changed(a, b) if a and b else 0.0

    def zoom_try(self, dy: int = -100, n: int = 3) -> dict:
        before, y0, base = self.clip(), self.st()["scrollY"], self.noise()
        self.notches(n, dy)
        time.sleep(1.1)
        after, y1 = self.clip(), self.st()["scrollY"]
        ch = changed(before, after) if before and after else 0.0
        return {"changed": round(ch, 4), "noise": round(base, 4), "pageMoved": round(y1 - y0),
                "zoomed": ch > max(0.015, base * 3 + 0.005)}


def run(args) -> dict:
    from playwright.sync_api import sync_playwright
    target = args.target
    if not target.startswith(("http://", "https://", "file:")):
        path, _, query = target.partition("?")   # a local page may carry a query string
        target = Path(path).resolve().as_uri() + ("?" + query if query else "")
    rep: dict = {"target": target, "checks": {}, "fails": []}
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="chrome")
        except Exception:
            browser = p.chromium.launch()
        opts = {"viewport": {"width": 1440, "height": 900}, "device_scale_factor": 1}
        if args.login:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from falcon_login import storage_state
            opts["storage_state"] = storage_state("wheel")
        ctx = browser.new_context(**opts)
        if args.storage:
            pairs = [s.split("=", 1) for s in args.storage]
            ctx.add_init_script("try{" + "".join(f"localStorage.setItem({json.dumps(k)},{json.dumps(v)});" for k, v in pairs) + "}catch(e){}")
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)[:160]))
        page.goto(target, wait_until="load", timeout=60000)
        page.wait_for_timeout(args.wait)
        if "/login" in page.url or page.locator("input[type=password]").count() and not args.login:
            rep["gated"] = True
            rep["fails"].append("gated: rerun with --login")
            browser.close()
            return rep
        for sel in args.click:   # the map sits behind a tab or a button
            page.locator(sel).first.click(timeout=15000)
            page.wait_for_timeout(1200)
        found = None
        for _ in range(12):   # maps often build after their data arrives
            found = page.evaluate(FIND_MAP, args.map)
            if found:
                break
            page.wait_for_timeout(700)
        if not found:
            rep["fails"].append("no map found (pass --map CSS)")
            browser.close()
            return rep
        rep["map"] = found
        page.wait_for_timeout(600)
        page.evaluate("document.querySelector('[data-wheel-check=map]').scrollIntoView({block:'nearest', behavior:'instant'})")
        page.wait_for_timeout(300)
        c = Check(page, args.wait)
        s0 = c.st()
        rep["pageScrolls"] = s0["pageScrolls"]
        home = s0["scrollY"]

        # 1. zoom: no click, no Ctrl
        c.hover(*c.centre()); time.sleep(0.8)
        z = c.zoom_try()
        ok = z["zoomed"] and abs(z["pageMoved"]) < 3
        rep["checks"]["zoom"] = dict(z, ok=ok)
        if not ok:
            rep["fails"].append("zoom: the wheel over the map " + ("scrolled the page instead of zooming" if abs(z["pageMoved"]) >= 3 else "did nothing"))

        # 2. escape: wheel-down over the map reaches the page
        if s0["pageScrolls"]:
            time.sleep(0.7)
            c.hover(*c.centre()); time.sleep(0.6)
            used, y0, got = 0, c.st()["scrollY"], False
            for _ in range(16):
                c.notches(4, 100); used += 4
                time.sleep(0.7)
                if c.st()["scrollY"] > y0 + 20:
                    got = True
                    break
                if c.st()["h"] and (c.st()["y"] + c.st()["h"] < 60):
                    break
            rep["checks"]["escape"] = {"ok": got, "notches": used}
            if not got:
                rep["fails"].append(f"escape: {used} wheel steps down over the map never scrolled the page")

            # 4. return: page scrolled a little, map cut off at the top; wheel-up brings it back before zooming
            page.evaluate(f"window.scrollTo({{top:{home}, behavior:'instant'}})")
            time.sleep(0.3)
            cut = round(c.st()["y"] - page.evaluate(TOP_INSET) + 160)   # scroll until 160 px of the map's top is hidden
            page.evaluate(f"window.scrollTo({{top:{home} + {cut}, behavior:'instant'}})")
            time.sleep(0.9)
            st = c.st()
            if cut > 0 and st["scrollY"] >= home + cut - 20 and st["y"] + st["h"] > 200 and st["y"] + st["h"] < st["vh"] - 20:
                c.hover(*c.centre()); time.sleep(0.6)
                y0 = st["scrollY"]
                c.notches(3, -100); time.sleep(0.9)
                back = y0 - c.st()["scrollY"]
                rep["checks"]["return"] = {"ok": back > 20, "pageUp": round(back)}
                if back <= 20:
                    rep["fails"].append("return: wheel-up over a map cut off at the top zoomed it instead of bringing the page back")
            page.evaluate(f"window.scrollTo({{top:{home}, behavior:'instant'}})")
            time.sleep(0.6)

            # 3. panel: at its end the wheel goes on to the page
            panel = page.evaluate(FIND_PANEL, args.panel)
            if panel:
                rep["panel"] = {k: panel[k] for k in ("id", "cls", "overscroll")}
                page.evaluate("(() => { const e = document.querySelector('[data-wheel-check=panel]'); e.scrollTop = e.scrollHeight; })()")
                time.sleep(0.4)
                x = panel["x"] + panel["w"] / 2
                y = min(max(panel["y"], 0) + min(panel["h"], 900) / 2, 860)
                c.hover(x, y); time.sleep(0.7)
                y0 = c.st()["scrollY"]
                c.notches(3, 100); time.sleep(0.9)
                moved = c.st()["scrollY"] - y0
                rep["checks"]["panel"] = {"ok": moved > 20, "pageDown": round(moved)}
                if moved <= 20:
                    rep["fails"].append("panel: a side panel at its end does not hand the wheel to the page")
                page.evaluate(f"window.scrollTo({{top:{home}, behavior:'instant'}})")
                time.sleep(0.5)

        # diagnosis of a failed zoom: what does make the wheel work?
        if args.diagnose and not rep["checks"]["zoom"]["ok"]:
            page.evaluate(f"window.scrollTo({{top:{home}, behavior:'instant'}})")
            time.sleep(0.6)
            c.hover(*c.centre()); time.sleep(0.5)
            page.keyboard.down("Control"); zc = c.zoom_try(); page.keyboard.up("Control")
            mode = "ctrl" if zc["zoomed"] else None
            if not mode:
                x, y = c.centre(); page.mouse.click(x, y); time.sleep(0.5)
                zk = c.zoom_try()
                mode = "click" if zk["zoomed"] else "none"
            rep["needs"] = mode

        if args.shots:
            out = Path(args.shots); out.mkdir(parents=True, exist_ok=True)
            page.evaluate(f"window.scrollTo({{top:{home}, behavior:'instant'}})"); time.sleep(0.4)
            page.screenshot(path=str(out / "wheel-desktop.png"))
        if errors:
            rep["pageErrors"] = errors[:4]
        browser.close()
    rep["ok"] = not rep["fails"]
    return rep


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("target")
    ap.add_argument("--login", action="store_true", help="password-protected *.falconshire.com page: fresh login via SSH")
    ap.add_argument("--map", help="CSS selector of the map (default: the largest MapLibre/Leaflet map, else a map-named box)")
    ap.add_argument("--panel", help="CSS selector of the side panel (default: the tallest scrolling box beside the map)")
    ap.add_argument("--click", action="append", default=[], metavar="SELECTOR", help="click this first (a tab or button that reveals the map); repeatable")
    ap.add_argument("--storage", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--wait", type=int, default=2500, help="ms to wait after load (default 2500)")
    ap.add_argument("--diagnose", action="store_true", help="after a failed zoom check, test whether Ctrl or a click enables the wheel")
    ap.add_argument("--shots", metavar="DIR", help="save a desktop screenshot there")
    args = ap.parse_args()
    rep = run(args)
    print(json.dumps(rep, ensure_ascii=False))
    sys.exit(0 if rep.get("ok") else 1)


if __name__ == "__main__":
    main()
