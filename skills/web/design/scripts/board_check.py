#!/usr/bin/env python3
"""Measured check for a canvas page (design skill, canvas.md): is everything the board draws readable where it rests,
and does the overview show what can be opened?

    python board_check.py <page.html | URL> [--login] [--views desktop,phone] [--board CSS] [--stops CSS] [--zones CSS]
                          [--storage KEY=VALUE] [--wait MS] [--shots DIR]

What it checks, on desktop (1440x900) and phone (440x760):
  fit      the page opens on the whole board and does not scroll
  small    at the opening view no text is drawn under the floor (12 px with Chinese, 11 px without), measured on
           screen after every transform; text the level hides (display, visibility, opacity) is not counted
  stops    the same at every stop the index flies to (default: [data-k-zone], the zone chips)
  busy     the opening view shows at most 90 pieces of text (titles, key numbers and the names of each zone's main cards): a figure, not a page
  nodes    desktop: at the opening view every zone shows at least 4 of its nodes ([data-k-item]) as things that can be
           pressed (drawn, at least 16 px, not covered); a zone with fewer than 4 nodes shows them all
  enter    a click on a zone at the opening view goes into it
Warnings (reported, never a failure, because they are judged from positions): a zone with no visible way-in label,
a zone that starts before the one ahead of it in reading order (a layer spanning 40% of the board is not a step), a desktop fit scale under 0.25.

The board is [data-k-board] and a zone's territory on it is [data-zone], unless --board and --zones name them.
One JSON line on stdout; exit code 1 when a check fails. page_check.py runs this for every canvas page.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

VIEWS = {"desktop": (1440, 900, 1, False), "phone": (440, 760, 2, True)}
BUSY = 90
NODES = 4          # canvas.md section 1: each zone draws its 4 to 7 main nodes at the overview
TARGET = 16        # px, the smallest side of a node that still holds one line at the 12 px floor
BACK = 0.08        # share of the board a zone may start before the previous one and still count as side by side
LAYER = 0.4        # a zone spanning this share of the board along the path is a layer under it, not a step on it
WAY_IN = r"放大|进入|展开|查看|›|→|zoom in|open|enter|explore"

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

OVERVIEW = r"""
([boardSel, zoneSel, stopSel, target, wayIn]) => {
  const board = document.querySelector(boardSel); if (!board) return null;
  const vw = innerWidth, vh = innerHeight, way = new RegExp(wayIn, 'i');
  const shown = (e) => { for (let a = e; a && a.nodeType === 1; a = a.parentElement) { const s = getComputedStyle(a);
    if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity < 0.05) return false; } return true; };
  const inView = (r) => r.width > 0 && r.height > 0 && r.right > 0 && r.bottom > 0 && r.left < vw && r.top < vh;
  const b = board.getBoundingClientRect();
  const items = [...board.querySelectorAll('[data-k-item]')].map(e => { const r = e.getBoundingClientRect();
    return { e, r, id: e.getAttribute('data-k-item') || '', cx: r.left + r.width / 2, cy: r.top + r.height / 2 }; });
  const pressable = (it) => { const r = it.r;
    if (!inView(r) || Math.min(r.width, r.height) < target || !shown(it.e) || !it.e.textContent.trim()) return false;
    if (getComputedStyle(it.e).pointerEvents === 'none' || it.cx < 0 || it.cy < 0 || it.cx > vw || it.cy > vh) return false;
    const hit = document.elementFromPoint(it.cx, it.cy); return !!hit && (it.e.contains(hit) || hit.contains(it.e) && hit.closest('[data-k-item]') === it.e); };
  const order = [...document.querySelectorAll(stopSel)].filter(e => shown(e) && e.getBoundingClientRect().width)
    .map(e => e.getAttribute('data-k-zone')).filter(Boolean);
  const zones = [...board.querySelectorAll(zoneSel)].filter(z => shown(z) && inView(z.getBoundingClientRect())).map(z => {
    const r = z.getBoundingClientRect();
    const mine = items.filter(it => z.contains(it.e) || (it.r.width && it.cx >= r.left && it.cx <= r.right && it.cy >= r.top && it.cy <= r.bottom));
    const total = new Set(mine.map(it => it.id)), open = new Set(mine.filter(pressable).map(it => it.id));
    let label = false;
    const walk = document.createTreeWalker(z, NodeFilter.SHOW_TEXT);
    for (let n = walk.nextNode(); n && !label; n = walk.nextNode())
      if (way.test(n.nodeValue) && shown(n.parentElement) && inView(n.parentElement.getBoundingClientRect())) label = true;
    // a spot of the territory that is not a node: where a reader clicks "the zone"
    let free = null;
    for (let gy = 1; gy < 8 && !free; gy++) for (let gx = 1; gx < 8 && !free; gx++) {
      const x = r.left + r.width * gx / 8, y = r.top + r.height * gy / 8;
      if (x < 2 || y < 2 || x > vw - 2 || y > vh - 2) continue;
      const hit = document.elementFromPoint(x, y);
      if (hit && z.contains(hit) && !hit.closest('[data-k-item],a[href]')) free = [Math.round(x), Math.round(y)]; }
    return { id: z.getAttribute('data-zone') || z.getAttribute('data-k-zone') || z.id || '', x: Math.round(r.left), y: Math.round(r.top),
      w: Math.round(r.width), h: Math.round(r.height), total: total.size, shown: open.size, wayIn: label, free,
      scale: z.offsetWidth ? Math.round(r.width / z.offsetWidth * 1000) / 1000 : null }; });
  const box = zones.reduce((a, z) => ({ l: Math.min(a.l, z.x), t: Math.min(a.t, z.y), r: Math.max(a.r, z.x + z.w), b: Math.max(a.b, z.y + z.h) }),
    { l: 1e9, t: 1e9, r: -1e9, b: -1e9 });
  const level = (document.querySelector('[data-level]') || {}).dataset;
  return { zones, order, board: { x: b.left, y: b.top, w: b.width, h: b.height }, box,
    used: zones.length ? { w: Math.round((box.r - box.l) / b.width * 100), h: Math.round((box.b - box.t) / b.height * 100) } : null,
    level: level ? level.level : null, hash: location.hash };
}
"""


def judge(found: dict) -> dict:
    small = [x for x in found["texts"] if x["px"] < (12 if x["cjk"] else 11) - 0.3]
    small.sort(key=lambda x: x["px"])
    sizes = [x["px"] for x in found["texts"]]
    return {"texts": len(sizes), "smallest": min(sizes) if sizes else None, "tooSmall": len(small), "examples": small[:6]}


def overview(ov: dict | None, name: str, zones_css: str) -> tuple[list, list, dict]:
    """Judge the opening view's zones: (fails, warns, summary). Each issue is (what, fix)."""
    fails, warns = [], []
    if not ov:
        return fails, warns, {}
    zones = ov["zones"]
    if not zones:
        if ov["order"] and name == "desktop":   # a phone has its own overview; its zone sections lie below it
            fails.append((f"{name} nodes: no zone territory is marked on the board ({zones_css}), so what the overview offers cannot be measured",
                          "put data-zone on each zone's territory, with the same name as its control (canvas.md section 6)"))
        return fails, warns, {}
    summary = {"zones": {z["id"]: {"shown": z["shown"], "of": z["total"]} for z in zones}, "used": ov["used"]}
    if name == "desktop":
        thin = [z for z in zones if z["shown"] < min(NODES, z["total"])]
        if thin:
            ex = ", ".join(f"{z['id']} {z['shown']} of {z['total']}" for z in thin[:7])
            fails.append((f"desktop nodes: {len(thin)} of {len(zones)} zones show fewer than {NODES} pressable nodes at the opening view ({ex})",
                          "draw each zone's 4 to 7 main nodes by name at the overview, as shapes that open (canvas.md section 1)"))
        blind = [z["id"] for z in zones if z["total"] and not z["wayIn"]]
        if blind:
            warns.append((f"desktop way in: {len(blind)} zones carry no visible way-in label at the opening view ({', '.join(blind[:7])})",
                          "add a plain way in to each territory, such as 放大看 › and the number of cards"))
        scale = min((z["scale"] for z in zones if z["scale"]), default=None)
        summary["scale"] = scale
        if scale and scale < 0.245:
            warns.append((f"desktop scale: the board is fitted at {scale}, under 0.25", "the board has too much on it: move content into cards or split the board"))
    # reading order is the index's order; a zone may sit beside the one before it (a lane), not behind it
    by_id = {z["id"]: z for z in zones}
    axis, size, span = ("x", "w", ov["box"]["r"] - ov["box"]["l"]) if name == "desktop" else ("y", "h", ov["box"]["b"] - ov["box"]["t"])
    path = [by_id[i] for i in ov["order"] if i in by_id and span > 0 and by_id[i][size] < LAYER * span]
    back = [f"{b['id']} after {a['id']}" for a, b in zip(path, path[1:]) if a[axis] - b[axis] > BACK * span]
    if back:
        way = "left of" if axis == "x" else "above"
        warns.append((f"{name} direction: in reading order {len(back)} zones start {way} the zone before them ({', '.join(back[:4])})",
                      "the main path runs one way; lanes sit side by side and only a short, labelled return runs back (canvas.md section 1)"))
    return fails, warns, summary


def enters(page, zone: dict, touch: bool, zones_css: str) -> bool | None:
    """Click a spot of the first zone that is not a node: the view must go into the zone."""
    if not zone.get("free"):
        return None
    before = page.evaluate(STATE, [zones_css, zone["id"]])
    x, y = zone["free"]
    (page.touchscreen.tap if touch else page.mouse.click)(x, y)
    page.wait_for_timeout(1100)
    after = page.evaluate(STATE, [zones_css, zone["id"]])
    return bool(after and before and (after["w"] > before["w"] * 1.25 or after["hash"] != before["hash"] or after["level"] != before["level"]))


STATE = r"""
([zoneSel, id]) => { const z = [...document.querySelectorAll(zoneSel)].find(e => (e.getAttribute('data-zone') || e.getAttribute('data-k-zone') || e.id || '') === id);
  const l = document.querySelector('[data-level]');
  return z ? { w: z.getBoundingClientRect().width, hash: location.hash, level: l ? l.dataset.level : null } : null; }
"""


def run(args, state=None) -> dict:
    """state: a signed-in storage state to reuse (page_check.py passes its own)."""
    from playwright.sync_api import sync_playwright
    target = args.target
    if not target.startswith(("http://", "https://", "file:")):
        path, _, query = target.partition("?")
        target = Path(path).resolve().as_uri() + ("?" + query if query else "")
    rep: dict = {"target": target, "views": {}, "fails": [], "warns": [], "issues": []}
    zones_css = f"{args.board} {args.zones}"

    def fail(what, fix, level="fail"):
        rep["fails" if level == "fail" else "warns"].append(f"{what}: {fix}")
        rep["issues"].append({"level": level, "what": what, "fix": fix})

    wanted = [v.strip() for v in getattr(args, "views", "desktop,phone").split(",") if v.strip() in VIEWS]
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="chrome", args=["--mute-audio"])
        except Exception:
            browser = p.chromium.launch(args=["--mute-audio"])
        for name in wanted:
            w, h, dsf, touch = VIEWS[name]
            opts = {"viewport": {"width": w, "height": h}, "device_scale_factor": dsf, "has_touch": touch, "is_mobile": touch}
            if args.login and state is None:
                sys.path.insert(0, str(Path(__file__).resolve().parent))
                from falcon_login import storage_state
                state = storage_state("board")
            if state:
                opts["storage_state"] = state
            ctx = browser.new_context(**opts)
            if args.storage:
                pairs = [s.split("=", 1) for s in args.storage]
                ctx.add_init_script("try{" + "".join(f"localStorage.setItem({json.dumps(k)},{json.dumps(v)});" for k, v in pairs) + "}catch(e){}")
            page = ctx.new_page()
            page.goto(target, wait_until="load", timeout=60000)
            page.wait_for_timeout(args.wait)
            if "/login" in page.url or "/_falcon-auth/" in page.url:
                rep["gated"] = True
                fail("gated: the page is behind the Falconshire login", "rerun with --login")
                ctx.close()
                break
            found = page.evaluate(MEASURE, args.board)
            view: dict = {"open": judge(found), "stops": {}}
            if not found["board"]:
                fail(f"{name}: no board found ({args.board})", "mark the board with data-k-board")
            if found["scrolls"]:
                fail(f"{name} fit: the page scrolls", "a canvas page is one window and only the board moves")
            if view["open"]["tooSmall"]:
                ex = ", ".join(f"{x['t']} ({x['px']} px)" for x in view["open"]["examples"][:3])
                fail(f"{name} small: {view['open']['tooSmall']} texts under the floor at the opening view, e.g. {ex}",
                     "hide them at this level or swap in a larger summary label")
            if view["open"]["texts"] > BUSY:
                fail(f"{name} busy: {view['open']['texts']} pieces of text at the opening view (at most {BUSY})", "the overview is a figure: keep titles, key numbers and node names")
            ov = page.evaluate(OVERVIEW, [args.board, args.zones, args.stops, TARGET, WAY_IN]) if found["board"] else None
            fails, warns, summary = overview(ov, name, zones_css)
            for what, fix in fails:
                fail(what, fix)
            for what, fix in warns:
                fail(what, fix, "warn")
            view["open"].update(summary)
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
                    fail(f"{name} stop {label}: {got['tooSmall']} texts under the floor, e.g. {ex}", "hide them at this level or set them larger")
                if args.shots:
                    page.screenshot(path=str(Path(args.shots) / f"board-{name}-{i + 1}.png"))
            if ov and ov["zones"]:
                # back to the opening view, then click the first zone itself
                page.goto("about:blank")
                page.goto(target, wait_until="load", timeout=60000)
                page.wait_for_timeout(args.wait)
                again = page.evaluate(OVERVIEW, [args.board, args.zones, args.stops, TARGET, WAY_IN])
                first = next((z for z in (again or {}).get("zones", []) if z.get("free")), None)
                went = enters(page, first, touch, zones_css) if first else None
                view["enter"] = went
                if went is False:
                    fail(f"{name} enter: a click on zone {first['id']} at the opening view does not go into it",
                         "a click on a zone flies into it (canvas.md section 4)")
            rep["views"][name] = view
            ctx.close()
        browser.close()
    rep["ok"] = not rep["fails"]
    return rep


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("target")
    ap.add_argument("--login", action="store_true", help="password-protected *.falconshire.com page: fresh login via SSH")
    ap.add_argument("--views", default="desktop,phone")
    ap.add_argument("--board", default="[data-k-board]", help="CSS selector of the board (default [data-k-board])")
    ap.add_argument("--stops", default="[data-k-zone]", help="CSS selector of the controls that fly to a zone (default [data-k-zone])")
    ap.add_argument("--zones", default="[data-zone]", help="CSS selector, inside the board, of each zone's territory (default [data-zone])")
    ap.add_argument("--storage", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--wait", type=int, default=1500, help="ms to wait after load (default 1500)")
    ap.add_argument("--shots", metavar="DIR", help="save a screenshot of the opening view and of every stop there")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    rep = run(args)
    print(json.dumps(rep, ensure_ascii=False))
    sys.exit(0 if rep.get("ok") else 1)


if __name__ == "__main__":
    main()
