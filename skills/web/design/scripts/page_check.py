#!/usr/bin/env python3
"""Measured contract of a page's type (design skill: types.md, maps.md, film.md). Real clicks in headless Chrome.

    python page_check.py <page.html | URL> [--type T] [--login] [--views desktop,phone] [--open CSS] [--detail CSS]
                         [--map CSS] [--click SELECTOR ...] [--storage KEY=VALUE] [--wait MS] [--page-js FILE] [--shots DIR]

The type comes from the page's own <meta name="page-type"> (or --type). What is checked:
  every type  nothing audible before a tap; when the page marks item openers (data-k-item, data-k-open): opening one
              changes the address, Esc and browser Back close it without leaving the site or moving the page, a
              floating card or drawer closes on a click outside it; small films open a window-sized player
  map         the map covers the window under the nav bar, nothing sits between nav and map, the panel floats over
              the map (never beside it) and is at most 400 px wide, DOM markers do not sit on each other; on the
              phone the map fills the screen and the detail is a bottom sheet; at 390×844 with a finger the sheet's grab
              bar steps peek → half → full → peek, a drag down reaches the peek, half shows at least three list rows, and
              a tap or a pan on the map drops it to the peek
  film        after the first play control is pressed the picture fills the window; Esc returns to the page
  film sound  on film pages and in K.theater: each film delivers sound data while it plays (the browser is muted), and
              the file it plays is named, to compare with the file that passed the sound check. A film silent on purpose
              carries data-k-silent on its play control or video
  K.theater   on any page: deep links and Back, Esc from native controls and after Tab, keyboard focus on return
              (including Forward), old subtitles disabled on a film change, scroll preserved after Esc and Back

One JSON object on stdout: fails (hard, each with its fix), unfinished (未核: a check stopped halfway or could not
measure, so the page is not cleared), warns (fix or justify in a line), notes. "pass" needs no fails and nothing
unfinished. Exit code 1 when anything fails, 3 when nothing failed but a check is unfinished. --page-js serves a local
copy of the hosted page.js (test a change before it is deployed).
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import sys
import threading
import time
from pathlib import Path
from urllib.parse import quote

TYPES = ["report", "dashboard", "tool", "map", "catalog", "film", "story", "hub", "slides", "game", "canvas", "free"]
LOOK = {"report": "report", "dashboard": "dashboard", "tool": "tool", "slides": "report", "canvas": "report"}   # every other type: showcase
VIEWS = {"desktop": dict(viewport={"width": 1440, "height": 900}),
         "phone": dict(viewport={"width": 440, "height": 760}, device_scale_factor=2, is_mobile=True, has_touch=True),
         "sheet": dict(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True)}

META = r"""() => { const g = n => (document.querySelector('meta[name="' + n + '"]') || {}).content || null;
  return { type: g('page-type'), look: g('page-look'), why: g('page-type-why') }; }"""

SOUND = r"""() => [...document.querySelectorAll('video,audio')].filter(m => !m.paused && !m.muted && m.volume > 0).length"""

FIND_MAP = r"""(sel) => {
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width >= 200 && r.height >= 160 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0.05; };
  let c = sel ? [...document.querySelectorAll(sel)] : [...document.querySelectorAll('.k-map,[data-k-map],.maplibregl-map,.mapboxgl-map,.leaflet-container')];
  c = c.filter(vis);
  if (!c.length && !sel) c = [...document.querySelectorAll('[id*=map i],[class*=map i],[id*=atlas i],[class*=atlas i]')]
      .filter(e => vis(e) && e.querySelector('canvas,svg'));
  if (!c.length) return null;
  const area = e => { const r = e.getBoundingClientRect(); return r.width * r.height; };
  c.sort((a, b) => area(b) - area(a));
  c[0].setAttribute('data-page-check', 'map');
  const r = c[0].getBoundingClientRect();
  return { left: r.left, top: r.top, right: r.right, bottom: r.bottom, w: r.width, h: r.height, scrollY: scrollY,
           vw: document.documentElement.clientWidth, vh: innerHeight };
}"""

FIND_PANEL = r"""() => {
  const map = document.querySelector('[data-page-check=map]').getBoundingClientRect();
  let el = document.querySelector('[data-k-detail=panel],[data-k-detail=sheet]');
  if (!el) {
    const c = [...document.querySelectorAll('body *')].filter(e => {
      const s = getComputedStyle(e); if (!/(auto|scroll)/.test(s.overflowY) || s.visibility === 'hidden' || s.display === 'none') return false;
      const r = e.getBoundingClientRect(); if (r.height < 180 || r.width < 200 || r.width > 620) return false;
      if (r.bottom < 0 || r.top > innerHeight) return false;
      return Math.min(r.bottom, map.bottom) - Math.max(r.top, map.top) > Math.min(r.height, map.height) * 0.5;
    });
    c.sort((a, b) => b.getBoundingClientRect().height - a.getBoundingClientRect().height);
    el = c[0];
    // the scrolling list sits inside the panel: take the outermost box of about the same width
    while (el && el.parentElement && el.parentElement !== document.body) {
      const p = el.parentElement.getBoundingClientRect();
      if (p.width > el.getBoundingClientRect().width + 60 || p.width > 620) break;
      el = el.parentElement;
    }
  }
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { left: r.left, top: r.top, right: r.right, bottom: r.bottom, w: r.width, h: r.height, marked: el.hasAttribute('data-k-detail') };
}"""

MARKERS = r"""() => {
  const map = document.querySelector('[data-page-check=map]');
  const m = [...map.querySelectorAll('.maplibregl-marker,.leaflet-marker-icon,[data-k-item]')].map(e => e.getBoundingClientRect())
    .filter(r => r.width >= 6 && r.width <= 96 && r.height >= 6 && r.height <= 96 && r.right > 0 && r.bottom > 0 && r.left < innerWidth && r.top < innerHeight);
  let pairs = 0;
  for (let i = 0; i < m.length; i++) for (let j = i + 1; j < m.length; j++) {
    const w = Math.min(m[i].right, m[j].right) - Math.max(m[i].left, m[j].left), h = Math.min(m[i].bottom, m[j].bottom) - Math.max(m[i].top, m[j].top);
    if (w > 0 && h > 0 && w * h > 0.5 * Math.min(m[i].width * m[i].height, m[j].width * m[j].height)) pairs++;
  }
  return { markers: m.length, overlapping: pairs };
}"""

LIT = r"""id => {
  const map = document.querySelector('[data-page-check=map]');
  if (!map) return null;
  const visible = e => {
    if (e.closest('a,button,[role=button]') && !e.closest('[data-k-item],[data-id],[class*=marker],[class*=pin],[class*=cluster]') && e.id !== id) return false;
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width && r.height && r.right > 0 && r.bottom > 0 && r.left < innerWidth && r.top < innerHeight &&
      s.visibility !== 'hidden' && +s.opacity > 0 && !e.closest('[data-k-detail],[data-k-view-touch],header,nav,[role=toolbar],.k-map__controls,' +
        '.leaflet-control,.maplibregl-ctrl,.mapboxgl-ctrl,.leaflet-popup,.maplibregl-popup,.mapboxgl-popup');
  };
  const marks = [...map.querySelectorAll('.maplibregl-marker,.mapboxgl-marker,.leaflet-marker-icon,[data-k-item],[data-on],[aria-current],[data-id],.marker,.pin,[class*="-pin"]')].filter(visible);
  const lit = marks.filter(e => {
    const key = e.dataset.kItem || e.dataset.id, on = e.getAttribute('data-on'), cur = e.getAttribute('aria-current');
    if (key && id && key !== id) return false;
    if (on !== null || cur !== null) return (on !== null && on !== 'false' && on !== '0') || !!(cur && cur !== 'false');
    return (id && (key === id || e.id === id)) || e.matches('.is-sel,.has-sel,.sel-pin,.selected,.is-selected,.highlighted,.is-current');
  });
  const lib = '.maplibregl-map,.mapboxgl-map,.leaflet-container';
  // a 3D scene shows the choice in the picture: no mark of this id, and no map library that would cluster it
  const scene = !map.closest(lib) && !map.querySelector(lib) && !marks.some(e => e.dataset.kItem === id || e.dataset.id === id);
  if (!lit.length && (!marks.length || scene) && (map.matches('canvas') || map.querySelector('canvas'))) return null;
  return lit.filter(e => !lit.some(other => other !== e && other.contains(e))).length;
}"""

PANEL_VISIBLE = r"""() => [...document.querySelectorAll('[data-k-detail=panel]')].some(e => {
  const r = e.getBoundingClientRect(), s = getComputedStyle(e);
  return r.width > 4 && r.height > 4 && r.right > 0 && r.bottom > 0 && r.left < innerWidth && r.top < innerHeight &&
         s.visibility !== 'hidden' && +s.opacity > 0;
})"""

OPENER = r"""(sel) => {
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width > 4 && r.height > 4 && r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth && s.visibility !== 'hidden' && s.display !== 'none'; };
  const hit = e => { const r = e.getBoundingClientRect(), t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return t && (e === t || e.contains(t) || t.contains(e)); };
  let c = [...document.querySelectorAll(sel || '[data-k-item],[data-k-open]')].filter(e => vis(e) && hit(e));
  const open = document.querySelector('[data-k-item-open]');
  if (open) c = c.filter(e => e.getAttribute('data-k-item') !== open.getAttribute('data-k-item-open') && !(open.contains(e) && !e.hasAttribute('data-k-item')));
  if (!c.length) return null;
  const rows = c.filter(e => !e.closest('[data-page-check=map]') || e.closest('[data-k-detail]'));   // a list row before a marker
  const e = rows[0] || c[0], r = e.getBoundingClientRect();
  return { x: r.left + r.width / 2, y: r.top + r.height / 2, bottom: r.bottom, id: e.getAttribute('data-k-item') || e.getAttribute('data-k-open') || '',
           row: !!rows.length, item: e.dataset.kItem, index: [...document.querySelectorAll(sel || '[data-k-item],[data-k-open]')].indexOf(e) };
}"""

STATE = r"""(detailSel) => {
  const box = e => { const r = e.getBoundingClientRect(); return { left: r.left, top: r.top, right: r.right, bottom: r.bottom, w: r.width, h: r.height }; };
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 4 && r.height > 4 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const base = { href: location.href, scrollY: scrollY, vw: innerWidth, vh: innerHeight };
  let e = document.querySelector('[data-k-item-open]');
  if (e) return Object.assign(base, { open: true, known: true, kind: e.getAttribute('data-k-detail'), rest: e.getAttribute('data-k-rest'), rect: box(e) });
  e = document.querySelector(".k-drawer[data-open='true']");
  if (e) return Object.assign(base, { open: true, known: true, kind: 'drawer', rect: box(e) });
  if (detailSel) { e = document.querySelector(detailSel); if (e && vis(e)) return Object.assign(base, { open: true, known: true, kind: e.getAttribute('data-k-detail'), rect: box(e) }); }
  return Object.assign(base, { open: false, known: !!(detailSel || document.querySelector('[data-k-detail],.k-drawer')) });
}"""

EMPTY = r"""([detailSel, mapOnly]) => {
  const surf = document.querySelector('[data-k-item-open]') || document.querySelector(".k-drawer[data-open='true']") || (detailSel && document.querySelector(detailSel));
  const pts = [[.12, .5], [.3, .85], [.08, .88], [.5, .12], [.2, .2], [.45, .6]];
  if (mapOnly) for (const x of [.1,.25,.4,.55,.65]) for (const y of [.18,.35,.55,.7,.81]) pts.push([x,y]);
  for (const [fx, fy] of pts) {
    const x = Math.round(innerWidth * fx), y = Math.round(innerHeight * fy), t = document.elementFromPoint(x, y);
    if (!t || (surf && surf.contains(t))) continue;
    if (mapOnly && (!t.closest('[data-page-check=map]') ||
        t.closest('[data-k-view-touch],[role=button],[role=toolbar],.marker,.pin,.popup,.k-map__controls,.maplibregl-ctrl,.mapboxgl-ctrl,.leaflet-control,.mapboxgl-marker,.leaflet-popup,.mapboxgl-popup,.maplibregl-popup,header,nav'))) continue;
    if (mapOnly && !t.matches('[data-page-check=map],.leaflet-container,.maplibregl-map,.mapboxgl-map,canvas,svg,.leaflet-tile,.leaflet-pane,.maplibregl-canvas-container,.mapboxgl-canvas-container')) {
      const r = t.getBoundingClientRect();
      if (!t.matches('svg rect,svg image') || r.width < 128 || r.height < 128) continue;
    }
    if (t.closest('[data-k-item],[data-k-open],[data-k-play],a,button,input,select,textarea,.maplibregl-marker,.leaflet-marker-icon,.leaflet-interactive')) continue;
    return { x, y };
  }
  return null;
}"""

VIDEO = r"""() => {
  const v = [...document.querySelectorAll('video')].map((e,i) => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return { i, w: r.width, h: r.height, left: r.left, top: r.top, playing: !e.paused && !e.ended, t: e.currentTime, muted: e.muted,
             shown: r.width > 40 && r.height > 30 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0 &&
                    r.right > 0 && r.left < innerWidth && r.bottom > 0 && r.top < innerHeight,
             inPlayer: !!e.closest('[data-k-detail=player],.k-theater,:fullscreen'), bg: e.muted && e.loop }; }).filter(v => v.shown);
  v.sort((a, b) => (b.playing - a.playing) || (b.w * b.h - a.w * a.h));
  return { videos: v, vw: innerWidth, vh: innerHeight, scrollY: scrollY };
}"""

FILM_TARGETS = r"""(elements, [detail, selector, posters]) => {
  const surface = document.querySelector('[data-k-item-open],.k-drawer[data-open=true]') ||
                  (selector && document.querySelector(selector));
  const videos = [...document.querySelectorAll('video')], targets = new Map();
  for (const [i,e] of elements.entries()) {
    if (detail ? !surface?.contains(e) : e.closest('[data-k-item-open],.k-drawer,[data-k-detail=player],.k-theater')) continue;
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    if (!r.width || !r.height || s.visibility === 'hidden' || +s.opacity === 0) continue;
    if (e.tagName !== 'VIDEO') {
      if (posters && !targets.has(i)) targets.set(i, {i});
      continue;
    }
    if ((e.muted && (e.loop || (!e.controls && e.autoplay))) || r.width < 40 || r.height < 30) continue;
    // Full-column instruction clips may stay in the text. A drawer is never a text column.
    const column = e.closest('article,main,[role=main],.k-prose');
    const width = Math.min(640, innerWidth - 32, column?.clientWidth || Infinity);
    if (!detail && r.width >= width * .95) continue;
    // Only a control covering the preview can stand in for pressing the video itself.
    const control = e.closest('[data-k-play]') || [...e.parentElement.children].find(b => {
      if (!b.matches('[data-k-play]')) return false;
      const q = b.getBoundingClientRect();
      return q.width && q.height && q.left <= r.x + r.width/2 && q.right >= r.x + r.width/2 &&
             q.top <= r.y + r.height/2 && q.bottom >= r.y + r.height/2;
    });
    const target = control && control.getClientRects().length ? elements.indexOf(control) : i;
    targets.set(target, {i:target, video:videos.indexOf(e), controls:e.controls, playing:!e.paused && !e.ended});
  }
  const all = [...targets.values()];
  return detail ? all : all.filter(t => t.video !== undefined).concat(all.filter(t => t.video === undefined).slice(0,1));
}"""

NEXT_ITEM = r"""(els, tried) => {
  // Markers may be rebuilt on zoom. A data-k-open names a shared drawer, not the item.
  let best = null;
  for (const [index,e] of els.entries()) {
    const item = e.dataset.kItem;
    if (tried.some(t => item ? item === t.item : index === t.index) || !e.getClientRects().length) continue;
    const row = !e.closest('[data-page-check=map]') || !!e.closest('[data-k-detail]');
    const film = e.querySelector('video,[data-k-play]') || /film|video|movie|播放|影片|视频|▶/i.test(e.outerHTML.slice(0,400));
    const score = (film ? 2 : 0) + (row ? 1 : 0);
    if (!best || score > best.score) best = {index, item, score};
    if (score === 3) break;
  }
  return best;
}"""

PLAYER = r"""(sel) => {
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width > 8 && r.height > 8 && r.bottom > 0 && r.top < innerHeight && s.visibility !== 'hidden' && s.display !== 'none'; };
  let c = [...document.querySelectorAll(sel || '[data-k-play]')].filter(vis);
  if (!c.length && !sel) c = [...document.querySelectorAll('button,[role=button],a')].filter(e => vis(e) && /播放|观看|^\s*▶|\bplay\b|\bwatch\b/i.test((e.textContent || '') + ' ' + (e.getAttribute('aria-label') || '')));
  if (!c.length && !sel) c = [...document.querySelectorAll('video')].filter(vis);
  if (!c.length) return null;
  const r = c[0].getBoundingClientRect();
  return { x: r.left + r.width / 2, y: r.top + r.height / 2, tag: c[0].tagName.toLowerCase() };
}"""


SHEET = r"""() => {
  const el = document.querySelector('[data-k-rest]');
  if (!el) return null;
  const r = el.getBoundingClientRect(), vh = innerHeight, vw = innerWidth;
  const ctl = 'a[href],button,input,select,textarea,label,summary,[role=button],[role=tab],[contenteditable]';
  // a point on the grab bar that is not a button or a field inside it
  const h = el.querySelector('[data-k-sheet-handle]') || el;
  const hr = h.getBoundingClientRect();
  let grab = null;
  for (let y = Math.max(hr.top, r.top) + 6; !grab && y < Math.min(hr.bottom, vh - 2, r.top + 60); y += 6)
    for (const fx of [.5, .4, .6, .3, .7, .2, .8]) {
      const x = Math.round(hr.left + hr.width * fx), t = document.elementFromPoint(x, Math.round(y));
      const c = t && t.closest(ctl), bar = c && (c.hasAttribute('data-k-sheet-grab') || (!/^(INPUT|SELECT|TEXTAREA)$/.test(c.tagName) && c.offsetWidth >= h.offsetWidth * 0.6));
      if (t && el.contains(t) && !(c && c !== h && h.contains(c) && !bar)) { grab = { x, y: Math.round(y) }; break; }
    }
  // rows in view: data-k-item rows inside the sheet, at least 3/4 visible inside every clipping box up to the sheet
  const clip = e => { let top = r.top, bottom = Math.min(r.bottom, vh);
    for (let p = e.parentElement; p && p !== el.parentElement; p = p.parentElement) {
      const s = getComputedStyle(p); if (/(auto|scroll|hidden|clip)/.test(s.overflowY)) { const q = p.getBoundingClientRect(); top = Math.max(top, q.top); bottom = Math.min(bottom, q.bottom); } }
    return [top, bottom]; };
  const rows = [...el.querySelectorAll('[data-k-item]')].filter(e => e.offsetHeight > 0 && getComputedStyle(e).visibility !== 'hidden');
  let shown = 0, firstTop = null;
  for (const e of rows) { const q = e.getBoundingClientRect(), [t, b] = clip(e), vis = Math.min(q.bottom, b) - Math.max(q.top, t);
    if (firstTop === null) firstTop = q.top;
    if (vis >= q.height * 0.75) shown++; }
  return { rest: el.getAttribute('data-k-rest'), top: Math.round(r.top), seen: Math.round(vh - Math.max(0, r.top)), vh, vw, grab,
           rows: rows.length, shown, head: firstTop === null ? null : Math.round(firstTop - r.top), open: !!document.querySelector('[data-k-item-open]') };
}"""

MAP_SPOT = r"""(sheetTop) => {
  const m = document.querySelector('[data-page-check=map]'), el = document.querySelector('[data-k-rest]');
  if (!m) return [];
  const r = m.getBoundingClientRect(), lo = Math.max(r.top, 0) + 8, hi = Math.min(r.bottom, sheetTop) - 8;
  const out = [], skip = '[data-k-item],[data-k-open],[data-k-play],a,button,input,select,textarea,label,[role=button],.maplibregl-marker,.leaflet-marker-icon,.leaflet-interactive,.maplibregl-ctrl,.leaflet-control,header,nav';
  for (let y = lo + (hi - lo) * 0.45; y >= lo && hi > lo; y -= 14)
    for (const fx of [.5, .3, .7, .15, .85]) {
      const x = Math.round(r.left + r.width * fx), t = document.elementFromPoint(x, Math.round(y));
      if (!t || (el && el.contains(t)) || !m.contains(t) && t !== m) continue;
      if (t.closest(skip)) continue;
      out.push({ x, y: Math.round(y), room: Math.round(hi - lo) });
      if (out.length >= 8) return out;
    }
  return out;
}"""


PLAY_FROM = r"""(v, part) => { if (part !== null) v.currentTime = v.duration * part; v.play().catch(() => {}); return v.currentTime; }"""

SOUND_DATA = r"""v => ({ file: v.currentSrc, t: v.currentTime, duration: Number.isFinite(v.duration) ? v.duration : null,
  bytes: v.webkitAudioDecodedByteCount, off: v.muted || v.volume === 0,
  silent: !!v.closest('[data-k-silent]') })"""


def touch_drag(page, x, y, dx, dy, steps=8):
    """One finger pressed at (x, y), moved by (dx, dy) and lifted: real touch events through CDP."""
    s = page.context.new_cdp_session(page)
    s.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    for i in range(1, steps + 1):
        s.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x + dx * i / steps, "y": y + dy * i / steps}]})
        page.wait_for_timeout(16)
    s.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    s.detach()


class Report:
    def __init__(self):
        self.fails, self.warns, self.notes, self.unfinished = [], [], [], []

    def fail(self, key, what, fix):
        if not any(f["id"] == key for f in self.fails):
            self.fails.append({"id": key, "what": what, "fix": fix})

    def warn(self, key, what, fix):
        if not any(f["id"] == key for f in self.warns):
            self.warns.append({"id": key, "what": what, "fix": fix})

    def stop(self, check, what, fix="fix what stopped it, then rerun page_check.py"):
        """未核: the check did not get to a result. Not a fault of the page, and not a pass either."""
        entry = {"id": check, "what": what, "fix": fix}
        if entry not in self.unfinished:
            self.unfinished.append(entry)

    def note(self, text):
        if text not in self.notes:
            self.notes.append(text)


def first_line(e: Exception) -> str:
    return next(iter(str(e).splitlines()), "")[:160] or type(e).__name__


def serve(folder: Path):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a, **k):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(folder)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def same_page(a: str, b: str) -> bool:
    return a.split("#")[0].split("?")[0] == b.split("#")[0].split("?")[0]


def tap(page, view, x, y):
    if view == "phone":
        page.touchscreen.tap(x, y)
    else:
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.up()


def fills_window(video, window):
    return video["w"] >= window["vw"] * .98 or video["h"] >= window["vh"] * .98


def film_sound(page, video):
    """Play the film from where it is, then from 25, 50 and 75%, until Chrome has decoded sound. The browser is muted, so
    nothing is heard. Returns the last reading with sound True, False (played everywhere, no sound data) or None (未核)."""
    for part in (None, .25, .5, .75):
        if part is not None:
            if not d["duration"]:
                return dict(d, sound=None, why="the film's length is unknown, so only its opening was played")
            if d["duration"] * (1 - part) < 1:
                break
        start = video.evaluate(PLAY_FROM, part, timeout=1500)
        if part and start < d["duration"] * part - 1:   # a server without range requests
            return dict(d, sound=None, why="the film cannot be moved forward here, so only its opening was played")
        for _ in range(40):
            page.wait_for_timeout(200)
            d = video.evaluate(SOUND_DATA, timeout=1500)
            if d["bytes"] or d["t"] - start >= .6:   # Chrome counts sound only once some has played
                break
        if d["bytes"]:
            return dict(d, sound=True)
        if d["bytes"] is None:
            return dict(d, sound=None, why="this browser does not count decoded sound")
        if d["t"] - start < .6:
            return dict(d, sound=None, why=f"the film did not play from {round(100 * (part or 0))}% in 8 s")
    return dict(d, sound=False)


def report_sound(rep, view, name, got, silent=False):
    """Judge one film's sound apart from the player's buttons. Returns what goes into the JSON."""
    key, silent = f"film-sound-{name}", silent or got["silent"]
    said = {"file": got["file"], "sound": {True: "yes", False: "none", None: "未核"}[got["sound"]]}
    if got["sound"] is None:
        rep.stop(key, f"{view}: sound of {name} 未核: {got['why']} ({got['file']})", "check that the film loads in system Chrome, then rerun")
    elif not got["sound"] and not silent:
        rep.fail(key, f"{view}: {name} plays without any sound data ({got['file']})",
                 "put the file that passed the sound check on the page (film.md); a film silent on purpose carries data-k-silent on its play control")
    elif got["sound"] and got["off"]:
        rep.warn(key, f"{view}: {name} has sound, but the player opens it muted or at volume 0", "play with sound after the visitor's tap")
    return said


def probe_films(page, view, a, rep, out, where, deadline, posters=True):
    """Press the preview, then measure its own video or the player that replaced it."""
    from playwright.sync_api import TimeoutError
    controls = page.locator("video,[data-k-play]")
    targets = controls.evaluate_all(FILM_TARGETS, [where != "page", a.detail, posters])
    measured = False
    for target in targets:
        if time.monotonic() >= deadline:
            break
        control = controls.nth(target["i"])
        y = page.evaluate("scrollY")
        before = page.evaluate(VIDEO)
        try:
            (control.tap if view == "phone" else control.click)(timeout=750)
        except TimeoutError:
            rep.note(f"{view}: could not press a film in {where}")
            continue
        page.wait_for_timeout(400)
        result = page.evaluate(VIDEO)
        previous = {v["i"] for v in before["videos"] if v["playing"]}
        choices = [v for v in result["videos"] if not v["bg"] and
                   (v["inPlayer"] or v["i"] == target.get("video") or (v["playing"] and v["i"] not in previous))]
        if choices:
            top = next((v for v in choices if v["inPlayer"]), choices[0])
            if top["playing"] or top["inPlayer"] or target.get("controls") or target.get("playing"):
                measured = True
                w, h = round(top["w"]), round(top["h"])
                out.setdefault("videos", []).append({"where": where, "w": w, "h": h})
                if not fills_window(top, result):
                    rep.fail("video-small", f"{view}: pressing play in {where} leaves a {w}×{h} film in a {result['vw']}×{result['vh']} window",
                             "use a poster or preview with data-k-play and open K.theater full-window (film.md)")
                if top["inPlayer"] or fills_window(top, result):
                    page.keyboard.press("Escape")
                    page.wait_for_timeout(250)
                elif top["playing"]:
                    page.locator("video").nth(top["i"]).evaluate("v => v.pause()", timeout=500)
        if page.evaluate("scrollY") != y:
            page.evaluate("y => scrollTo(0,y)", y)
    return measured


def sample_details(page, view, a, rep, out, first):
    """Try up to four more rows, preferring film labels, without disturbing history checks."""
    from playwright.sync_api import TimeoutError
    deadline = time.monotonic() + 4.5
    rows = page.locator(a.open or "[data-k-item],[data-k-open]")
    if page.evaluate(STATE, a.detail)["open"]:
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
    tried = [first]
    while len(tried) < 5 and time.monotonic() < deadline:
        candidate = rows.evaluate_all(NEXT_ITEM, tried)
        if not candidate:
            break
        tried.append(candidate)
        row = rows.nth(candidate["index"])
        try:
            (row.tap if view == "phone" else row.click)(timeout=500)
        except TimeoutError:
            continue
        page.wait_for_timeout(350)
        st = page.evaluate(STATE, a.detail)
        if not st["open"]:
            continue
        if probe_films(page, view, a, rep, out, st.get("kind") or "detail", deadline):
            break
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)


def items(page, view, a, rep: Report, kind_of_page: str, out: dict):
    """Open an item, then close it four ways."""
    hard = rep.fail if kind_of_page == "map" else rep.warn
    op = page.evaluate(OPENER, a.open)
    if not op and view == "phone":       # the list is under a sheet at its peek: step the sheet up once
        sh = page.evaluate("() => { const e = document.querySelector('[data-k-rest=peek]'); if (!e) return null; const r = e.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + 14 }; }")
        if sh:
            tap(page, view, sh["x"], sh["y"])
            page.wait_for_timeout(500)
            op = page.evaluate(OPENER, a.open)
    if not op:
        if kind_of_page == "map" and view == "desktop":
            rep.fail("openers", "nothing on the page is marked as opening an item, so the detail contract could not be measured",
                     'put data-k-item="<id>" on rows and markers that open an item (or pass --open CSS)')
        return
    before = page.evaluate(STATE, a.detail)
    if before["open"]:           # a default item is open: close it first so the entry is clean
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)
        before = page.evaluate(STATE, a.detail)
        op = page.evaluate(OPENER, a.open) or op

    check_item(page, view, a, rep, kind_of_page, out, op, before, hard)
    if not any(v["where"] != "page" for v in out.get("videos", [])) and same_page(page.url, before["href"]):
        sample_details(page, view, a, rep, out, op)


def check_item(page, view, a, rep, kind_of_page, out, op, before, hard):
    def opened(st):
        return st["open"] if st["known"] else st["href"] != before["href"]

    tap(page, view, op["x"], op["y"])
    page.wait_for_timeout(450)
    st = page.evaluate(STATE, a.detail)
    out["opener"] = op["id"]
    if not opened(st):
        rep.note(f"{view}: clicking the first opener ({op['id'] or 'unnamed'}) opened nothing that could be seen; item checks skipped")
        return
    out["detail"] = st.get("kind") or "unmarked"
    if kind_of_page == "map" and view == "desktop" and op["row"]:
        lit = page.evaluate(LIT, op["id"])
        if not lit:
            page.wait_for_timeout(400)
            lit = page.evaluate(LIT, op["id"])
        out["lit"] = lit
        shown = page.evaluate("() => document.querySelector('[data-k-item-open]')?.getAttribute('data-k-item-open')")
        if not lit and shown and op["id"] and shown != op["id"]:
            rep.note(f"desktop: {op['id']} opened {shown}, which has no marker of its own; the lit marker was not measured")
        elif lit is None:
            rep.note("desktop: canvas selection cannot be verified from DOM markers")
        elif not lit:
            rep.fail("map-lit", f"desktop: opening list item {op['id']} left no selected marker on the map",
                     "light its pin or containing cluster at every zoom and mark it data-on or aria-current")
    probe_films(page, view, a, rep, out, out["detail"], time.monotonic() + 4.5)
    moved = st["scrollY"] - before["scrollY"]
    sheet_top = (st.get("rect") or {}).get("top", 0)
    reveal = view == "phone" and 0 < moved < st["vh"] / 2 and op.get("bottom", 0) > sheet_top >= op.get("bottom", 0) - moved
    if reveal:
        rep.note(f"phone: the page moved {round(moved)} px so the sheet does not cover the tapped item")
    elif abs(moved) > 1:
        rep.fail("jump", f"{view}: opening an item moved the page by {round(st['scrollY'] - before['scrollY'])} px", "never scroll on a click: no scrollIntoView, no hash navigation; write the address with history.pushState (K.detail does)")
    if st["href"] == before["href"]:
        hard("address", f"{view}: opening an item did not change the address", "name the open item in the URL (#id): K.detail from the hosted page.js writes it and keeps Back inside the site")
    if view == "phone":
        if kind_of_page == "map" and st.get("rect"):
            r = st["rect"]
            sheet = st.get("kind") == "sheet" or (r["bottom"] >= st["vh"] - 2 and r["w"] >= st["vw"] - 2)
            if not sheet:
                rep.fail("phone-sheet", f"phone: the detail is not a bottom sheet (it is {round(r['w'])}×{round(r['h'])} at y={round(r['top'])})", "on phones the detail is a sheet anchored to the bottom, full width, with three rests (K.sheet)")
        return
    # Esc
    page.keyboard.press("Escape")
    page.wait_for_timeout(500)
    s2 = page.evaluate(STATE, a.detail)
    if opened(s2):
        hard("esc", "Esc did not close the open item", "Esc closes every detail (K.detail handles it); a list panel goes back to its list")
        return
    # Back
    op = page.evaluate(OPENER, a.open) or op
    tap(page, view, op["x"], op["y"])
    page.wait_for_timeout(450)
    if not opened(page.evaluate(STATE, a.detail)):
        rep.note("the item did not open a second time; Back not measured")
        return
    try:
        page.go_back(wait_until="commit", timeout=4000)
    except Exception:
        pass
    page.wait_for_timeout(600)
    if not same_page(page.url, before["href"]) or page.url.startswith(("about:", "chrome:")):
        rep.fail("back", "browser Back left the site instead of closing the open item", "push one history entry when an item opens and close it on popstate (K.detail does); switching items replaces the entry")
        return
    s3 = page.evaluate(STATE, a.detail)
    if opened(s3):
        hard("back", "browser Back did not close the open item", "close the detail on popstate (K.detail does)")
    else:
        try:
            page.go_forward(wait_until="commit", timeout=4000)
        except Exception:
            pass
        page.wait_for_timeout(600)
        if not opened(page.evaluate(STATE, a.detail)):
            rep.warn("forward", "browser Forward did not reopen the item", "restore the item from the address on popstate (K.detail does)")
    # a click outside
    st = page.evaluate(STATE, a.detail)
    if not opened(st):
        op = page.evaluate(OPENER, a.open) or op
        tap(page, view, op["x"], op["y"])
        page.wait_for_timeout(450)
        st = page.evaluate(STATE, a.detail)
    kind = st.get("kind")
    if not st.get("open") or kind not in ("card", "drawer", "panel"):
        if st.get("open") and not kind:
            rep.note('the open surface carries no data-k-detail, so the click-outside rule could not be chosen; mark it card, panel or drawer')
        return
    panel = kind == "panel" and kind_of_page == "map"
    pt = page.evaluate(EMPTY, [a.detail, panel])
    if not pt:
        rep.note("no empty spot found for the click-outside test")
        return
    tap(page, view, pt["x"], pt["y"])
    page.wait_for_timeout(700)
    after = page.evaluate(STATE, a.detail)
    still = after["open"]
    if panel and still and after["href"].split("@")[0] != st["href"].split("@")[0]:
        rep.note("the map click selected another region, so the empty-map click was not measured")
        return
    out["outside"] = "stays" if still else "closes"
    if kind in ("card", "drawer") and still:
        (rep.fail if kind == "card" else rep.warn)("outside", f"a click outside the open {kind} did not close it", "a floating card or drawer closes on a click outside it (K.detail kind card/drawer; with page.js loaded the kit drawer does it too)")
    if panel and still:
        rep.warn("panel-stays", "clicking empty map left the detail open", "return to the list unless outside: 'none' is intentional")
    if panel and not page.evaluate(PANEL_VISIBLE):
        rep.warn("panel-hidden", "clicking empty map hid the list panel", "close the detail only and show the list in the same panel")


def check_map(page, view, a, rep: Report, out: dict):
    m = page.evaluate(FIND_MAP, a.map)
    if not m:
        rep.fail("map", f"{view}: no map found on the page", "type map needs a map on the first screen (mark a hand-made one with data-k-map), or the page is another type")
        return
    if m["top"] > m["vh"] * 0.9:
        rep.fail("map-first", f"{view}: the map starts at y={round(m['top'])}, below the first screen", "on a map page the map is the first screen; a page that opens with a cover is a story with a map in it")
        return
    out["map"] = {"w": round(m["w"]), "h": round(m["h"]), "top": round(m["top"]), "window": [m["vw"], m["vh"]]}
    if m["top"] > 60:
        rep.fail(f"{view}-band", f"{view}: {round(m['top'])} px sit above the map (nav bar and anything under it)", "nav bar at most 56 px and nothing between it and the map: move headlines, tickers and chip rows into the panel or onto the map")
    if m["left"] > 1 or m["right"] < m["vw"] - 2:
        rep.fail(f"{view}-width", f"{view}: the map is {round(m['w'])} px wide in a {m['vw']} px window", "the map runs edge to edge; the panel floats over it instead of taking a column")
    if m["bottom"] < m["vh"] - 2:
        rep.fail(f"{view}-height", f"{view}: the map ends at y={round(m['bottom'])} of {m['vh']}", "the map reaches the bottom of the window: height calc(100svh - nav)")
    if view != "desktop":
        return
    p = page.evaluate(FIND_PANEL)
    if p:
        out["panel"] = {"w": round(p["w"]), "left": round(p["left"])}
        beside = p["left"] >= m["right"] - 2 or p["right"] <= m["left"] + 2
        if beside:
            rep.fail("panel-beside", f"the {round(p['w'])} px panel sits beside the map and takes that width from it", "float the panel over the map's right edge (position absolute inside the map's stage, 12-16 px margin)")
        if p["w"] > 404:
            rep.warn("panel-width", f"the panel is {round(p['w'])} px wide", "360-400 px")
        if p["left"] + p["w"] / 2 < m["vw"] / 2:
            rep.warn("panel-side", "the panel is on the left", "the panel floats on the right; zoom and legend take the left")
    mk = page.evaluate(MARKERS)
    out["markers"] = mk
    if mk["overlapping"]:
        rep.fail("markers", f"{mk['overlapping']} pairs of markers sit on top of each other at the opening view", "cluster near markers (Leaflet.markercluster, or a MapLibre source with cluster: true); a cluster click zooms to its bounds")


def check_sheet(page, a, rep: Report, out: dict):
    """The phone sheet at 390×844 with a finger: the grab bar reaches all three rests, a drag goes down to the peek,
    half shows at least three rows, a tap or a pan on the map drops it to the peek (types.md, maps.md)."""
    if not page.evaluate(FIND_MAP, a.map):
        return
    s = page.evaluate(SHEET)
    if not s:
        rep.note("sheet (390×844): no K.sheet on the page (no data-k-rest), so its rests were not measured")
        return
    if s["open"]:
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)

    def state():
        st = page.evaluate(SHEET)
        if not st:
            raise RuntimeError(f"the sheet left the page (no data-k-rest) at {page.url[:120]}")
        return st

    def grab_tap():
        st = state()
        if not st["grab"]:
            return None
        page.touchscreen.tap(st["grab"]["x"], st["grab"]["y"])
        page.wait_for_timeout(550)
        return state()["rest"]

    def go(rest):
        for _ in range(4):
            if state()["rest"] == rest:
                return True
            if grab_tap() is None:
                return False
        return state()["rest"] == rest

    res = out.setdefault("sheet", {})
    if not state()["grab"]:
        rep.fail("sheet-grab", "sheet (390×844): no free spot on the grab bar to tap", "a grab bar at the top of the sheet, outside any button or field (K.sheet handle)")
        return
    # 1. the grab bar steps through all three rests and comes back to the peek
    go("peek")
    seen = [state()["rest"]] + [grab_tap() for _ in range(3)]
    res["taps"] = seen
    if not {"peek", "half", "full"} <= set(seen) or seen[-1] != seen[0]:
        rep.fail("sheet-steps", f"sheet (390×844): taps on the grab bar went {' → '.join(str(x) for x in seen)}; " + ("it never reaches the peek" if "peek" not in seen else "it does not pass every rest and come back"),
                 "a tap on the grab bar steps peek → half → full → peek (hosted page.js 1.1)")
    # 2. a drag down from half settles on the peek
    if go("half"):
        st = state()
        touch_drag(page, st["grab"]["x"], st["grab"]["y"], 0, round(st["vh"] * 0.3))
        page.wait_for_timeout(600)
        res["drag_down_from_half"] = state()["rest"]
        if res["drag_down_from_half"] != "peek":
            rep.fail("sheet-drag", f"sheet (390×844): a drag down from half ended at {res['drag_down_from_half']}", "a drag on the grab bar settles on the nearest rest, the peek included (K.sheet)")
    # 3. half shows the list, not just the head
    if go("half"):
        page.wait_for_timeout(300)
        st = state()
        res["half"] = {"px": st["seen"], "share": round(st["seen"] / st["vh"], 2), "rows_shown": st["shown"], "head_px": st["head"]}
        if st["rows"] and st["shown"] < 3:
            rep.fail("sheet-half-rows", f"sheet (390×844): at half ({st['seen']} px) only {st['shown']} list row{'s' if st['shown'] != 1 else ''} show; the head above the first row takes {st['head']} px",
                     "half is the working height: at least three rows under the pinned head. Pin only grip, title and search; let chips, filters and notes scroll with the list (hosted page.js 1.1 grows half to fit three rows)")
        elif not st["rows"]:
            rep.note("sheet (390×844): no data-k-item rows in the sheet, so rows at half were not counted")
        if st["rows"] and st["head"] and st["seen"] > st["vh"] * 0.6:
            rep.warn("sheet-head", f"sheet (390×844): half covers {round(100 * st['seen'] / st['vh'])}% of the screen, because the head above the first row takes {st['head']} px",
                     "shrink the pinned head on phones so half stays near 50% and the map keeps the top half")
    # 4-6. a tap on empty map at half, a pan at half, a tap at full: each drops it to the peek.
    #      A spot whose tap opens something (a region drawn on a canvas) is closed again and the next spot tried.
    def where(u):   # the page and the open item, not the map view (#item@zoom/lat/lng)
        base, _, h = u.partition("#")
        return base, h.split("@")[0]

    def on_map(rest, act, key, fid, what):
        tried = 0
        for _ in range(4):
            if not go(rest):
                return
            st = state()
            pts = page.evaluate(MAP_SPOT, st["top"])[tried:]
            if not pts:
                if rest == "half":
                    rep.note(f"sheet (390×844): no empty map above the {rest} sheet for the {what} test")
                return
            pt, href = pts[0], page.url
            act(pt, st)
            page.wait_for_timeout(900)
            st2 = state()
            if st2["open"] or where(page.url) != where(href):
                tried += 1
                page.keyboard.press("Escape")
                page.wait_for_timeout(500)
                if where(page.url) != where(href) and not state()["open"]:
                    try:
                        page.go_back(wait_until="commit", timeout=4000)
                    except Exception:
                        pass
                    page.wait_for_timeout(600)
                continue
            res[key] = st2["rest"]
            if st2["rest"] != "peek":
                rep.fail(fid, f"sheet (390×844): a {what} on the map left the {rest} sheet at {st2['rest']}",
                         "a tap or a pan on the map drops the sheet to the peek (maps.md; hosted page.js 1.1 does it)")
            return
        rep.note(f"sheet (390×844): every map spot tried for the {what} test opened something; not measured")

    on_map("half", lambda pt, st: page.touchscreen.tap(pt["x"], pt["y"]), "map_tap_from_half", "sheet-map-tap", "tap")
    on_map("half", lambda pt, st: touch_drag(page, pt["x"], pt["y"], -70 if pt["x"] > st["vw"] / 2 else 70, 0), "map_pan_from_half", "sheet-map-pan", "pan")
    on_map("full", lambda pt, st: page.touchscreen.tap(pt["x"], pt["y"]), "map_tap_from_full", "sheet-map-tap", "tap")


def check_theater(page, view, a, rep: Report, out: dict):
    """Exercise the hosted player through its public controls. Keep each failure independent of later checks."""
    from playwright.sync_api import TimeoutError

    base = page.url.split("#")[0]
    buttons = page.locator("[data-k-play]:visible")
    player = page.locator(".k-theater:visible")
    video = player.locator("video")
    results = out.setdefault("film_checks", {})
    out["page_js"] = page.evaluate("window.K?.page?.version")
    controls = buttons.evaluate_all("""bs => bs.map((b, i) => {
        const r = b.getBoundingClientRect();
        return {i, id: b.dataset.kPlay, captions: !!(b.dataset.subtitles || b.querySelector('track')),
                lower: r.top + scrollY + r.height/2 > innerHeight && r.left >= 0 && r.left + r.width/2 < innerWidth};
    }).filter(b => b.id)""")
    if not controls:
        rep.note(f"{view}: no visible data-k-play controls for the theater checks")
        return
    first = controls[0]

    def opened(p, film):
        v = p.locator(".k-theater:visible video")
        v.wait_for(state="visible", timeout=3500)
        actual = v.evaluate("v => v.closest('.k-theater').dataset.kItemOpen")
        if actual != film:
            raise ValueError(f"expected film {film}, opened {actual}")

    def start(control, keyboard=False):
        b = buttons.nth(control["i"])
        film = b.get_attribute("data-k-play", timeout=1500)
        if keyboard:
            b.focus(timeout=1500)
            page.keyboard.press("Enter")
        elif view == "phone":
            b.tap(timeout=3000)
        else:
            b.click(timeout=3000)
        opened(page, film)
        return film

    def close(p, key="Esc"):
        if key == "Back":
            # Return from evaluate before Back can destroy the document (a broken deep link).
            p.evaluate("() => { setTimeout(() => history.back(), 0); }")
        else:
            p.keyboard.press("Escape")
        try:
            p.locator(".k-theater:visible").wait_for(state="hidden", timeout=1500)
        except TimeoutError:
            raise ValueError(f"{key} left the player open") from None
        p.wait_for_timeout(150)   # browser scroll restoration and deferred focus
        if not same_page(p.url, base):
            raise ValueError(f"{key} left the page for {p.url[:120]}")
        if "#watch=" in p.url:
            raise ValueError(f"{key} kept the film address {p.url[:120]}")

    def test(name, case, fix, action, *args):
        key = "film-" + name
        try:
            if player.count():   # a previous Escape may have been swallowed
                close(page, "Back")
            detail = action(*args)
            results.setdefault(key, {})[case] = detail if detail is not None else True
        except Exception as e:
            reason = str(e).splitlines()[0][:180]
            results.setdefault(key, {})[case] = False
            out.setdefault("film_errors", {}).setdefault(key, {})[case] = reason
            if not isinstance(e, ValueError):
                fix = "check media loading and control visibility in system Chrome, then rerun the player check"
            rep.fail(key, f"{view}, {case}: {reason}", fix)

    def deeplink():
        link = page.context.new_page()  # inherits --login, --storage and the --page-js route
        try:
            link.goto("about:blank")   # commit a real previous entry, unlike the initial empty document
            link.goto(base + "#watch=" + quote(first["id"]), wait_until="domcontentloaded", timeout=45000)
            link.wait_for_timeout(a.wait)
            opened(link, first["id"])
            if not link.locator(".k-theater:visible video").evaluate("v => v.paused"):
                raise ValueError("a linked film started playing without a tap")
            close(link, "Back")
        finally:
            link.close()

    def native(button):
        start(first)
        page.wait_for_function("() => { const v = document.querySelector('.k-theater video'); return v.readyState >= 2 && v.currentTime > 0; }", timeout=8000)
        # Chrome reports decoded audio only once some has played
        page.wait_for_timeout(600)
        skip = ("the site draws its own film controls" if not video.evaluate("v => v.controls") else
                "Chrome offers it only for a film with sound data (see film-sound)" if button == "mute" and not video.evaluate("v => v.webkitAudioDecodedByteCount") else None)
        if skip:   # about the button only; the sound itself is judged in sound()
            rep.note(f"{view}: native {button} button not tested, {skip}")
            close(page)
            return "skipped"
        page.wait_for_function("""() => {
            const v = document.querySelector('.k-theater video');
            return v.controls && v.readyState >= 2 && v.currentTime > 0;
        }""", timeout=8000)
        r = video.bounding_box()
        # Chrome's 48px buttons sit above the timeline. Mute precedes fullscreen and the overflow menu.
        x = r["x"] + (24 if button == "play" else r["width"] - 120)
        y = r["y"] + r["height"] - 48
        page.mouse.move(x, y)
        page.wait_for_timeout(150)
        prop = "paused" if button == "play" else "muted"
        before = video.evaluate(f"v => v.{prop}")
        page.mouse.click(x, y)
        page.wait_for_timeout(150)
        if video.evaluate(f"v => v.{prop}", timeout=1000) == before:
            raise RuntimeError(f"native {button} click at ({round(x)}, {round(y)}) did not change {prop}")
        close(page)

    def sound(control):
        film = start(control)
        said = report_sound(rep, view, film, film_sound(page, video), buttons.nth(control["i"]).get_attribute("data-k-silent") is not None)
        close(page)
        return said

    def tabs(count):
        start(first)
        escaped = []
        for i in range(count + 1):
            if i:
                page.keyboard.press("Tab")
            if not player.evaluate("el => el.contains(document.activeElement)", timeout=1000):
                escaped.append(i)
        close(page)
        if escaped:
            raise ValueError(f"focus left the player after {escaped[0]} Tab presses")

    def focus():
        film = start(first, keyboard=True)
        for step in ("Enter", "Forward"):
            if step == "Forward":
                page.evaluate("history.forward()")
                opened(page, film)
            close(page)
            if page.evaluate("document.activeElement?.dataset.kPlay") != film:
                raise ValueError(f"after {step} and Esc, focus did not return to a play control for {film}")

    def captions(one, two):
        film = start(one)
        page.wait_for_timeout(2000)
        # Removed tracks disappear from video.textTracks but can still paint a cue. Keep the objects.
        old = video.evaluate_handle("v => [...v.textTracks]")
        try:
            if not old.evaluate("ts => ts.length"):
                raise ValueError(f"no text track to check on {film}")
            close(page)
            if start(two) == film:
                raise ValueError("both play controls opened the same film")
            page.wait_for_timeout(500)
            modes = video.evaluate("""(v, old) => ({
                removed: old.filter(t => ![...v.textTracks].includes(t)).map(t => t.mode),
                current: [...v.textTracks].map(t => t.mode)
            })""", old)
            close(page)
            if (any(m != "disabled" for m in modes["removed"]) or modes["current"].count("showing") > 1
                    or any(m not in ("disabled", "showing") for m in modes["current"])):
                raise ValueError(f"track modes after switching films: {modes}")
            return modes
        finally:
            old.dispose()

    def scroll(control, key):
        b = buttons.nth(control["i"])
        b.evaluate("b => b.scrollIntoView({block:'center', inline:'nearest', behavior:'instant'})")
        page.wait_for_timeout(250)
        y = page.evaluate("scrollY")
        if y <= 2:
            raise RuntimeError("could not scroll down to the lower play control")
        start(control)
        during = page.evaluate("scrollY")
        close(page, key)
        after = page.evaluate("scrollY")
        if max(abs(y - during), abs(y - after)) > 2:
            raise ValueError(f"scrollY before, during and after playback: {y}, {during}, {after}")
        return [y, during, after]

    test("deeplink-back", "#watch", "open linked films paused and put a clean page entry under the film (K.detail.restore)", deeplink)
    if view == "desktop":   # touch Chrome has a different controls overlay
        for button in ("play", "mute"):
            test("esc-controls", button, "use native controls and refocus the video after playback or volume changes so Esc reaches the player", native, button)
    if view == a.views.split(",")[0].strip():   # the same files play in every view
        for control in {c["id"]: c for c in reversed(controls)}.values():
            test(f"sound-{control['id']}", "play", "open the film this play control names", sound, control)
    for n in (1, 3, 6):
        test("tab-esc", f"Tab × {n}", "cycle Tab inside the player and handle Esc before native controls consume it (K.theater)", tabs, n)
    test("focus-return", "keyboard", "return focus to the film's play control with preventScroll, including after Forward", focus)
    one = next((c for c in controls if c["captions"]), None)
    if not one and page.locator(".k-theater video track").count():
        one = first   # some sites supply subtitles through K.theater({items}) only
    two = next((c for c in controls if one and c["id"] != one["id"]), None)
    if one and two:
        test("caption-ghost", "switch", "set every old text track to disabled before removing it, and show at most one new track", captions, one, two)
    else:
        rep.note(f"{view}: film-caption-ghost skipped (no subtitle track or no second film)")
    lower = next((c for c in controls if c["lower"]), None)
    if lower and page.evaluate("document.scrollingElement.scrollHeight > innerHeight + 2"):
        for key in ("Esc", "Back"):
            test("scroll", key, "keep scrollY when opening and restore it on both Esc and Back; focus with preventScroll", scroll, lower, key)
    else:
        rep.note(f"{view}: film-scroll skipped (no lower play control on a scrollable page)")


def check_film(page, view, a, rep: Report, out: dict):
    pl = page.evaluate(PLAYER, a.open)
    if not pl:
        rep.fail("play", f"{view}: no play control found", "a film page offers its film on the first screen: a button with data-k-play (K.theater)")
        return
    y0 = page.evaluate("scrollY")
    href0 = page.url
    tap(page, view, pl["x"], pl["y"])
    v = None
    for _ in range(12):
        page.wait_for_timeout(400)
        v = page.evaluate(VIDEO)
        if v["videos"] and v["videos"][0]["playing"] and v["videos"][0]["t"] > 0:
            break
    vids = [x for x in v["videos"] if not x["bg"]] or v["videos"]
    if not vids:
        rep.fail("play", f"{view}: pressing the play control showed no video", "the play control opens the full-window player (K.theater)")
        return
    top = vids[0]
    if not top["playing"]:
        rep.note(f"{view}: the film did not start in the test browser; its size was measured paused")
    out["film"] = {"w": round(top["w"]), "h": round(top["h"]), "window": [v["vw"], v["vh"]], "share_of_width": round(100 * top["w"] / v["vw"])}
    fills = fills_window(top, v)
    if not fills:
        rep.fail(f"{view}-film-size", f"{view}: the playing picture is {round(top['w'])}×{round(top['h'])} in a {v['vw']}×{v['vh']} window ({round(100 * top['w'] / v['vw'])}% of its width)",
                 "play in the full-window player: black ground, the frame as large as it fits (K.theater); never in a drawer, a card or a column")
    theater = page.locator(".k-theater:visible").count()
    if view == a.views.split(",")[0].strip() and not (theater and page.locator("[data-k-play]").count()):   # check_theater does the others
        out["film"]["sound"] = report_sound(rep, view, "main", film_sound(page, page.locator("video").nth(top["i"])))
    if view != "desktop" and not theater:
        return
    page.keyboard.press("Escape")
    page.wait_for_timeout(600)
    v2 = page.evaluate(VIDEO)
    big = [x for x in v2["videos"] if not x["bg"] and x["playing"] and (x["w"] >= v2["vw"] * 0.98 or x["h"] >= v2["vh"] * 0.98)]
    if big or page.locator(".k-theater:visible").count():
        rep.fail("film-esc", "Esc did not leave the player", "Esc, the back arrow and browser Back all return to the page (K.theater)")
    elif abs(v2["scrollY"] - y0) > 1:
        rep.fail("film-return", f"leaving the player moved the page by {round(v2['scrollY'] - y0)} px", "return to the scroll position the page had")
    if not same_page(page.url, href0):
        rep.fail("film-back", "leaving the player left the page", "the player is a layer on the page with its own history entry")
    elif theater:
        check_theater(page, view, a, rep, out)
    else:
        rep.note(f"{view}: no .k-theater player, so the hosted player checks were skipped")


def board_checks(a, url, state, rep: Report, out: dict):
    """A canvas page's own measurements (board_check.py, canvas.md): run here so publishing, marathon and review get
    them with the type contract instead of as one more command to remember."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import board_check
        got = board_check.run(argparse.Namespace(target=url, login=False, views=a.views, board="[data-k-board]", stops="[data-k-zone]",
                                                 zones="[data-zone]", storage=a.storage, wait=max(a.wait, 1500), shots=a.shots), state=state)
    except Exception as e:
        rep.stop("board", f"board: check stopped: {first_line(e)}")
        return
    out["board"] = {view: {"open": {k: v for k, v in d["open"].items() if k != "examples"}, "enter": d.get("enter"),
                           "stops": {k: [v["texts"], v["tooSmall"]] for k, v in d["stops"].items()}} for view, d in got["views"].items()}
    for i, issue in enumerate(got["issues"]):
        (rep.fail if issue["level"] == "fail" else rep.warn)(f"board-{i}", "canvas " + issue["what"], issue["fix"])


def run(a) -> dict:
    from playwright.sync_api import sync_playwright
    rep, out = Report(), {}
    t = a.target
    srv = None
    if t.startswith(("http://", "https://")):
        url = t
    else:
        src = Path(t).resolve()
        srv = serve(src.parent)
        url = f"http://127.0.0.1:{srv.server_address[1]}/{src.name}"
    out["url"] = t
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="chrome", args=["--mute-audio"])
        except Exception:
            browser = p.chromium.launch(args=["--mute-audio"])
            rep.note("system Chrome not found; the bundled Chromium cannot play H.264, so films may be measured paused")
        state = None
        if a.login:
            try:
                sys.path.insert(0, str(Path(__file__).resolve().parent))
                from falcon_login import storage_state
                state = storage_state("page_check")
            except Exception as e:
                rep.note(f"--login: no fresh login ({str(e)[:100]})")
        def open_page(view, errors):
            ctx = browser.new_context(**VIEWS[view], **({"storage_state": state} if state else {}))
            if a.storage:
                pairs = dict(kv.split("=", 1) for kv in a.storage)
                ctx.add_init_script("try{const p=%s;for(const k in p)localStorage.setItem(k,p[k])}catch(e){}" % json.dumps(pairs))
            if a.page_js:
                body = Path(a.page_js).read_text(encoding="utf-8")
                ctx.route("**/kit/page.js", lambda route: route.fulfill(body=body, content_type="application/javascript"))
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)[:160]))
            try:
                page.goto(url, wait_until="networkidle", timeout=45000)
            except Exception as e:
                if "Timeout" not in str(e):
                    rep.fail("load", f"the page does not load: {str(e).splitlines()[0][:140]}", "publish the file, or remove the links to it")
                    ctx.close()
                    return None, None
                rep.note(f"{view}: network never went idle in 45 s; measured anyway")
            if "/_falcon-auth/" in page.url:
                out["gated"] = True
                rep.fail("gated", "the page is behind the Falconshire login", "rerun with --login, or check the local build")
                ctx.close()
                return None, None
            page.wait_for_timeout(a.wait)
            for sel in a.click:
                page.click(sel, timeout=5000)
                page.wait_for_timeout(500)
            return ctx, page

        kind = a.type
        for view in [v.strip() for v in a.views.split(",") if v.strip()]:
            errors = []
            ctx, page = open_page(view, errors)
            if not page:
                break
            meta = page.evaluate(META)
            kind = a.type or (meta["type"] or "").strip().lower() or None
            if view == a.views.split(",")[0].strip():
                out["type"], out["look"] = kind, meta["look"] or (LOOK.get(kind, "showcase") if kind else None)
                if not kind:
                    rep.fail("type", "the page does not say what type it is", 'add <meta name="page-type" content="…"> (types.md: report, dashboard, tool, map, catalog, film, story, hub, slides, game, canvas, or free with page-type-why)')
                elif kind not in TYPES:
                    rep.fail("type", f'unknown page-type "{kind}"', "one of: " + ", ".join(TYPES))
                elif kind == "free" and not (meta["why"] and meta["look"]):
                    rep.fail("free", "page-type free without its reason or look", 'add <meta name="page-type-why" content="one sentence"> and <meta name="page-look">')
            if page.evaluate(SOUND):
                rep.fail("sound", f"{view}: something plays with sound before any tap", "sound starts only from the visitor's tap; a preview loop is muted")
            res = out.setdefault(view, {})
            try:
                if kind == "map":
                    check_map(page, view, a, rep, res)
                if kind == "film":
                    check_film(page, view, a, rep, res)
                has_films = kind != "film" and page.locator("[data-k-play]:visible").count()
                probe_films(page, view, a, rep, res, "page", time.monotonic() + 4.5, posters=kind != "film")
                if kind != "film" or page.locator("[data-k-item],[data-k-open]").count():
                    items(page, view, a, rep, kind or "", res)
                if has_films:
                    # Item checks may leave a drawer or phone sheet covering the play controls.
                    film_ctx, film_page = open_page(view, errors)
                    if film_page:
                        try:
                            check_theater(film_page, view, a, rep, res)
                        finally:
                            film_ctx.close()
            except Exception as e:
                rep.stop(view, f"{view}: check stopped: {first_line(e)}")
            if errors:
                rep.note(f"{view}: page errors: " + "; ".join(errors[:3]))
            if a.shots:
                Path(a.shots).mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(Path(a.shots) / f"page-check-{view}.png"))
            ctx.close()
        if kind == "map" and "phone" in a.views and not out.get("gated"):   # the sheet, with a finger, at the reviewer's phone size
            errors = []
            ctx, page = open_page("sheet", errors)
            if page:
                try:
                    check_sheet(page, a, rep, out)
                except Exception as e:
                    import traceback
                    at = traceback.extract_tb(e.__traceback__)[-1].lineno
                    rep.stop("sheet", f"sheet: check stopped at page_check.py:{at}: {first_line(e)}")
                if errors:
                    rep.note("sheet: page errors: " + "; ".join(errors[:3]))
                if a.shots:
                    page.screenshot(path=str(Path(a.shots) / "page-check-sheet.png"))
                ctx.close()
        browser.close()
    if kind == "canvas" and not out.get("gated") and not any(f["id"] == "load" for f in rep.fails):
        board_checks(a, url, state, rep, out)   # after the browser above has closed: one Playwright session at a time
    if srv:
        srv.shutdown()
    out.update(fails=rep.fails, unfinished=rep.unfinished, warns=rep.warns, notes=rep.notes,
               **{"pass": not rep.fails and not rep.unfinished})
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("target")
    ap.add_argument("--type", choices=TYPES, help="override or supply the page's type")
    ap.add_argument("--views", default="desktop,phone")
    ap.add_argument("--login", action="store_true", help="fresh Falconshire login for a protected live URL")
    ap.add_argument("--open", metavar="CSS", help="what to click to open an item, or the play control on a film page")
    ap.add_argument("--detail", metavar="CSS", help="the detail surface, on a page that does not mark it")
    ap.add_argument("--map", metavar="CSS", help="the map element, when it is not found by itself")
    ap.add_argument("--click", action="append", default=[], metavar="SELECTOR", help="click first (a tab or a cover that hides the page); repeatable")
    ap.add_argument("--storage", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--wait", type=int, default=1200, help="ms to wait after load")
    ap.add_argument("--page-js", metavar="FILE", help="serve this local file as the hosted kit/page.js")
    ap.add_argument("--shots", metavar="DIR", help="save one screenshot per view at the end of its checks")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    out = run(a)
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(1 if out["fails"] else 3 if out["unfinished"] else 0)


if __name__ == "__main__":
    main()
