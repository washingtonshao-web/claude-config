#!/usr/bin/env python3
"""Measured check for a canvas page (design skill, canvas.md): is everything the board draws readable where it rests?

    python board_check.py <page.html | URL> [--login] [--board CSS] [--stops CSS] [--storage KEY=VALUE] [--wait MS] [--shots DIR]

What it checks, on desktop (1440x900) and phone (440x760):
  fit      the page opens on the whole board and does not scroll
  small    at the opening view no text is drawn under the floor (12 px with Chinese, 11 px without), measured on
           screen after every transform; text the level hides (display, visibility, opacity) is not counted
  stops    the same at every stop the index flies to (default: [data-k-zone], the zone chips)
  busy     the opening view shows at most 90 pieces of text (titles, key numbers and the names of each zone's main cards): a figure, not a page

The board is [data-k-board] unless --board names it. One JSON line on stdout; exit code 1 when a check fails.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

VIEWS = {"desktop": (1440, 900, 1, False), "phone": (440, 760, 2, True)}
BUSY = 90

MEASURE = r"""
(boardSel) => {
  const board = document.querySelector(boardSel);
  const vw = innerWidth, vh = innerHeight, out = [];
  const shown = (e) => { for (let a = e; a && a.nodeType === 1; a = a.parentElement) { const s = getComputedStyle(a);
    if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity < 0.05) return false; } return true; };
  const scaleOf = (e) => {
    if (e instanceof SVGGraphicsElement && e.getScreenCTM) { const m = e.getScreenCTM(); if (m) return Math.hypot(m.a, m.b); }
    let k = 1;
    for (let a = e; a && a.nodeType === 1; a = a.parentElement) { const s = getComputedStyle(a);
      if (s.transform && s.transform !== 'none') { const m = new DOMMatrixReadOnly(s.transform); k *= Math.hypot(m.a, m.b); }
      if (s.zoom && +s.zoom && +s.zoom !== 1) k *= +s.zoom; }
    return k; };
  const walk = document.createTreeWalker(board || document.body, NodeFilter.SHOW_TEXT);
  for (let n = walk.nextNode(); n; n = walk.nextNode()) {
    const t = n.nodeValue.replace(/\s+/g, ' ').trim(); if (!t) continue;
    const e = n.parentElement; if (!e || e.closest('script,style,[data-k-minimap],[hidden]')) continue;
    const range = document.createRange(); range.selectNodeContents(n); const r = range.getBoundingClientRect();
    if (!r.width || !r.height || r.right < 0 || r.bottom < 0 || r.left > vw || r.top > vh) continue;
    if (!shown(e)) continue;
    const px = parseFloat(getComputedStyle(e).fontSize) * scaleOf(e);
    out.push({ t: t.slice(0, 24), px: Math.round(px * 10) / 10, cjk: /[㐀-鿿]/.test(t) });
  }
  const de = document.documentElement;
  return { board: !!board, texts: out, scrolls: de.scrollHeight > vh + 2 || de.scrollWidth > vw + 2 };
}
"""


def judge(found: dict) -> dict:
    small = [x for x in found["texts"] if x["px"] < (12 if x["cjk"] else 11) - 0.3]
    small.sort(key=lambda x: x["px"])
    sizes = [x["px"] for x in found["texts"]]
    return {"texts": len(sizes), "smallest": min(sizes) if sizes else None, "tooSmall": len(small), "examples": small[:6]}


def run(args) -> dict:
    from playwright.sync_api import sync_playwright
    target = args.target
    if not target.startswith(("http://", "https://", "file:")):
        path, _, query = target.partition("?")
        target = Path(path).resolve().as_uri() + ("?" + query if query else "")
    rep: dict = {"target": target, "views": {}, "fails": []}
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="chrome")
        except Exception:
            browser = p.chromium.launch()
        for name, (w, h, dsf, touch) in VIEWS.items():
            opts = {"viewport": {"width": w, "height": h}, "device_scale_factor": dsf, "has_touch": touch, "is_mobile": touch}
            if args.login:
                sys.path.insert(0, str(Path(__file__).resolve().parent))
                from falcon_login import storage_state
                opts["storage_state"] = storage_state("board")
            ctx = browser.new_context(**opts)
            if args.storage:
                pairs = [s.split("=", 1) for s in args.storage]
                ctx.add_init_script("try{" + "".join(f"localStorage.setItem({json.dumps(k)},{json.dumps(v)});" for k, v in pairs) + "}catch(e){}")
            page = ctx.new_page()
            page.goto(target, wait_until="load", timeout=60000)
            page.wait_for_timeout(args.wait)
            if "/login" in page.url and not args.login:
                rep["gated"] = True
                rep["fails"].append("gated: rerun with --login")
                ctx.close()
                break
            found = page.evaluate(MEASURE, args.board)
            view: dict = {"open": judge(found), "stops": {}}
            if not found["board"]:
                rep["fails"].append(f"{name}: no board found ({args.board})")
            if found["scrolls"]:
                rep["fails"].append(f"{name} fit: the page scrolls; a canvas page is one window and only the board moves")
            if view["open"]["tooSmall"]:
                ex = ", ".join(f"{x['t']} ({x['px']} px)" for x in view["open"]["examples"][:3])
                rep["fails"].append(f"{name} small: {view['open']['tooSmall']} texts under the floor at the opening view, e.g. {ex}: "
                                    "hide them at this level or swap in a larger summary label")
            if view["open"]["texts"] > BUSY:
                rep["fails"].append(f"{name} busy: {view['open']['texts']} pieces of text at the opening view (at most {BUSY}); the overview is a figure")
            if args.shots:
                out = Path(args.shots); out.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(out / f"board-{name}-open.png"))
            stops = page.locator(args.stops)
            for i in range(min(stops.count(), 12)):
                stop = stops.nth(i)
                if not stop.is_visible():
                    continue
                label = (stop.get_attribute("data-k-zone") or stop.inner_text() or str(i)).strip()[:20]
                stop.click()
                page.wait_for_timeout(1100)
                got = judge(page.evaluate(MEASURE, args.board))
                view["stops"][label] = got
                if got["tooSmall"]:
                    ex = ", ".join(f"{x['t']} ({x['px']} px)" for x in got["examples"][:3])
                    rep["fails"].append(f"{name} stop {label}: {got['tooSmall']} texts under the floor, e.g. {ex}")
                if args.shots:
                    page.screenshot(path=str(Path(args.shots) / f"board-{name}-{i + 1}.png"))
            rep["views"][name] = view
            ctx.close()
        browser.close()
    rep["ok"] = not rep["fails"]
    return rep


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("target")
    ap.add_argument("--login", action="store_true", help="password-protected *.falconshire.com page: fresh login via SSH")
    ap.add_argument("--board", default="[data-k-board]", help="CSS selector of the board (default [data-k-board])")
    ap.add_argument("--stops", default="[data-k-zone]", help="CSS selector of the controls that fly to a zone (default [data-k-zone])")
    ap.add_argument("--storage", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--wait", type=int, default=1500, help="ms to wait after load (default 1500)")
    ap.add_argument("--shots", metavar="DIR", help="save a screenshot of the opening view and of every stop there")
    args = ap.parse_args()
    rep = run(args)
    print(json.dumps(rep, ensure_ascii=False))
    sys.exit(0 if rep.get("ok") else 1)


if __name__ == "__main__":
    main()
