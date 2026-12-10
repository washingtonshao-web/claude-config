/* Falconshire map wheel (no dependencies). One wheel behaviour for every map at any scale -- world, country, city.
   Desktop (hover + fine pointer): the wheel zooms the map as soon as the pointer is over it, with no click and no
   Ctrl, and the page is never trapped. Touch screens are left alone: each map keeps its own gestures.

   K.mapWheel(map, opts)       a MapLibre or Leaflet map. opts: panels (selector or elements that scroll beside the
                               map), minZoom (treat this zoom as the widest view), out (levels wider than
                               the page's own widest view that the wheel may go; default 3), rate (false keeps the map's own
                               wheel speed), down (false: no "more below" button; {bottom: px} moves it), bar (false: leave the page
                               scrollbar alone), top (px covered by a sticky header; found automatically)
   K.mapWheel.gate(el, opts)   a hand-made SVG or canvas map. Returns {mine(e)}: call it first in your wheel handler
                               and leave the event alone (no preventDefault) when it answers false.
                               opts: atMin() -> true at the widest view, top
   K.mapWheel.down(el, opts)   the "more below" button for a hand-made map
   K.mapWheel.panels(list)     let side panels hand the wheel to the page at their ends

   The rules (design skill, maps.md "Interaction"):
   1. Over the map the wheel zooms at once.
   2. A wheel run that began on the page keeps scrolling the page while the pointer has not moved, so scrolling past
      a map never zooms it by accident.
   3. The map takes the wheel only when it is in view; until then the wheel finishes bringing it into view.
   4. At the widest view, wheel-down scrolls the page.
   5. A side panel scrolls inside itself and hands the wheel to the page at its top and bottom.
   6. The page scrollbar is 24 px wide and always drawn: the far right is where the reader moves the page.
   Served as one copy from https://tiles.falconshire.com/kit/wheel.js so a change here reaches every site. */
(function () {
  var K = window.K = window.K || {};
  if (K.mapWheel) return;

  var STREAK = 400;   // ms: wheel steps closer than this belong to one run
  var TOL = 12;       // px of slack when deciding whether the map is in view
  var desk = window.matchMedia ? matchMedia("(hover: hover) and (pointer: fine)") : { matches: true };
  var run = { at: -1e9, x: 0, y: 0 };   // the last wheel step that went to the page
  var maps = [];

  function now() { return performance.now(); }
  function toPage(e) { run.at = now(); run.x = e.screenX; run.y = e.screenY; return false; }
  function inRun(e) {
    return now() - run.at < STREAK && Math.abs(e.screenX - run.x) < 4 && Math.abs(e.screenY - run.y) < 4;
  }
  // wheel steps anywhere outside a map start or continue a page run
  window.addEventListener("wheel", function (e) {
    for (var i = 0; i < maps.length; i++) if (maps[i].contains(e.target)) return;
    if (!e.ctrlKey) toPage(e);
  }, { capture: true, passive: true });

  // the nearest thing that scrolls around the map: an ancestor box, else the page
  function scroller(el) {
    for (var n = el.parentElement; n && n !== document.body && n !== document.documentElement; n = n.parentElement) {
      var oy = getComputedStyle(n).overflowY;
      if ((oy === "auto" || oy === "scroll") && n.scrollHeight > n.clientHeight + 1) return n;
    }
    return document.scrollingElement || document.documentElement;
  }
  function canScroll(el) {
    var s = scroller(el);
    if (s === document.scrollingElement || s === document.documentElement) {
      if (getComputedStyle(document.documentElement).overflowY === "hidden" || getComputedStyle(document.body).overflowY === "hidden") return false;
      return s.scrollHeight > window.innerHeight + 1;
    }
    return true;
  }
  // height covered by a sticky or fixed bar at the top of the window
  function topInset() {
    var n = document.elementFromPoint(Math.round(window.innerWidth / 2), 2);
    for (; n && n !== document.body && n !== document.documentElement; n = n.parentElement) {
      var p = getComputedStyle(n).position;
      if (p === "fixed" || p === "sticky") return Math.max(0, Math.round(n.getBoundingClientRect().bottom));
    }
    return 0;
  }
  // true when `n`, or a box between it and the map, scrolls by itself (a list floating over the map)
  function scrollsInside(n, stop) {
    for (; n && n !== stop && n.nodeType === 1; n = n.parentElement) {
      var oy = getComputedStyle(n).overflowY;
      if ((oy === "auto" || oy === "scroll") && n.scrollHeight > n.clientHeight + 1) return true;
    }
    return false;
  }
  function cached(fn, ms) {
    var at = -1e9, v;
    return function () { var t = now(); if (t - at > ms) { v = fn(); at = t; } return v; };
  }

  function gate(el, o) {
    o = o || {};
    if (typeof el === "string") el = document.querySelector(el);
    if (maps.indexOf(el) < 0) maps.push(el);
    var scrolls = cached(function () { return canScroll(el); }, 600);
    var inset = cached(function () { return typeof o.top === "function" ? o.top() : o.top != null ? o.top : topInset(); }, 1000);
    return {
      el: el,
      mine: function (e) {
        if (!desk.matches) return true;                    // touch: the map's own code decides
        if (e.ctrlKey || e.metaKey) return true;           // a trackpad pinch, or a deliberate Ctrl + wheel
        var dy = e.deltaY;
        if (!dy || Math.abs(e.deltaX) > Math.abs(dy)) return toPage(e);
        if (!scrolls()) return true;                       // nothing to scroll: the map is the page
        if (inRun(e)) return toPage(e);                    // rule 2
        var r = el.getBoundingClientRect(), top = inset(), vh = window.innerHeight;
        if (dy > 0) {
          if (r.bottom > vh + TOL && r.top > top + TOL) return toPage(e);   // rule 3: the rest of the map is below
          if (o.atMin && o.atMin(e)) return toPage(e);                      // rule 4
        } else if (r.top < top - TOL && r.bottom < vh - TOL) return toPage(e);   // rule 3: its top is above
        return true;
      }
    };
  }

  // side panels: at their top and bottom the wheel carries on to the page (the browser does it once
  // overscroll-behavior is auto); phones keep what the site set, so a bottom sheet does not drag the page
  function panels(list) {
    if (!list) return;
    if (typeof list === "string") list = document.querySelectorAll(list);
    else if (list.nodeType) list = [list];
    var apply = function () {
      for (var i = 0; i < list.length; i++) if (list[i]) list[i].style.overscrollBehaviorY = desk.matches ? "auto" : "";
    };
    apply();
    if (desk.addEventListener) desk.addEventListener("change", apply);
  }

  var CSS = ".k-map-down{position:absolute;left:50%;bottom:14px;z-index:1100;transform:translateX(-50%);width:44px;height:44px;" +
    "padding:0;border:1px solid rgba(20,24,30,.14);border-radius:50%;background:rgba(255,255,255,.94);color:#1f2328;" +
    "box-shadow:0 2px 10px rgba(8,10,14,.22);cursor:pointer;display:grid;place-items:center;transition:opacity .18s}" +
    ".k-map-down[hidden]{display:none}.k-map-down:hover{background:#fff}" +
    ".k-map-down:focus-visible{outline:2px solid #006ba2;outline-offset:2px}" +
    "@media (hover:none),(pointer:coarse){.k-map-down{display:none}}";
  function addCss() {
    if (document.getElementById("k-map-wheel-css")) return;
    var st = document.createElement("style");
    st.id = "k-map-wheel-css"; st.textContent = CSS;
    document.head.appendChild(st);
  }
  // a round "more below" button at the bottom of the map, shown while the page continues under it
  function down(el, o) {
    o = o || {};
    if (typeof el === "string") el = document.querySelector(el);
    if (!el || el.querySelector(":scope > .k-map-down")) return null;
    addCss();
    var zh = /^zh/i.test(document.documentElement.lang || el.lang || "zh");
    var b = document.createElement("button");
    b.type = "button"; b.className = "k-map-down"; b.hidden = true;
    b.setAttribute("aria-label", zh ? "向下看更多内容" : "More below the map");
    b.title = zh ? "下方还有内容" : "More below";
    b.innerHTML = '<svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true"><path d="M5 7.5l5 5 5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
    if (o.bottom != null) b.style.bottom = o.bottom + "px";
    if (getComputedStyle(el).position === "static") el.style.position = "relative";
    ["pointerdown", "mousedown", "dblclick", "touchstart", "wheel"].forEach(function (t) {
      b.addEventListener(t, function (e) { e.stopPropagation(); }, { passive: true });
    });
    b.addEventListener("click", function (e) {
      e.stopPropagation();
      var s = scroller(el), r = el.getBoundingClientRect();
      var by = Math.max(120, Math.round(r.bottom - topInset() - 8));
      (s === document.scrollingElement || s === document.documentElement ? window : s).scrollBy({ top: by, behavior: "smooth" });
    });
    el.appendChild(b);
    var sync = function () {
      var s = scroller(el), r = el.getBoundingClientRect(), page = s === document.scrollingElement || s === document.documentElement;
      var y = page ? window.scrollY : s.scrollTop, vh = page ? window.innerHeight : s.clientHeight;
      var below = s.scrollHeight - (y + vh);
      // shown on the first screen only: the page continues well below, and the map's bottom edge is in view
      b.hidden = !(canScroll(el) && below > 160 && y < 80 && r.bottom <= window.innerHeight + 80 && r.bottom > window.innerHeight * 0.5);
    };
    var raf = 0, tick = function () { if (!raf) raf = requestAnimationFrame(function () { raf = 0; sync(); }); };
    window.addEventListener("scroll", tick, { passive: true, capture: true });
    window.addEventListener("resize", tick);
    if (window.ResizeObserver) new ResizeObserver(tick).observe(document.documentElement);
    setTimeout(sync, 0); setTimeout(sync, 1500);
    return b;
  }

  // The page scrollbar on a page with a map: 24 px wide and always drawn, so it is easy to grab -- over the map the
  // wheel zooms, so the bar at the far right is where the reader goes to move the page (owner, 2026-12-11).
  // Colours follow the page: a dark page gets a dark track.
  function pageBar() {
    if (!desk.matches || document.getElementById("k-map-wheel-bar")) return;
    var s = document.scrollingElement || document.documentElement;
    if (getComputedStyle(document.documentElement).overflowY === "hidden" || getComputedStyle(document.body).overflowY === "hidden") return;
    if (s.scrollHeight <= window.innerHeight + 1) return;
    var rgb = function (el) { var m = /rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?/.exec(getComputedStyle(el).backgroundColor); return m && (m[4] == null || +m[4] > 0.5) ? [+m[1], +m[2], +m[3]] : null; };
    var c = rgb(document.body) || rgb(document.documentElement) || [255, 255, 255];
    var dark = (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) / 255 < 0.4;
    var t = dark ? { track: "#14171c", edge: "#2a2f37", thumb: "#69727e", hover: "#8a94a1", active: "#aab3bf" }
                 : { track: "#e9e8e3", edge: "#d4d2ca", thumb: "#6f767c", hover: "#4f565b", active: "#33393d" };
    var st = document.createElement("style");
    st.id = "k-map-wheel-bar";
    st.textContent = "@media (hover:hover) and (pointer:fine){" +
      "html::-webkit-scrollbar{width:24px;background:" + t.track + "}" +
      "html::-webkit-scrollbar-track{background:" + t.track + ";border-left:1px solid " + t.edge + "}" +
      "html::-webkit-scrollbar-thumb{background:" + t.thumb + ";border:2px solid " + t.track + ";border-radius:12px;min-height:56px}" +
      "html::-webkit-scrollbar-thumb:hover{background:" + t.hover + "}" +
      "html::-webkit-scrollbar-thumb:active{background:" + t.active + "}" +
      "@supports (-moz-appearance:none){html{scrollbar-width:auto;scrollbar-color:" + t.thumb + " " + t.track + "}}}";
    document.head.appendChild(st);
  }
  function barSoon(o) {
    if (o && o.bar === false) return;
    setTimeout(pageBar, 0); setTimeout(pageBar, 1500); setTimeout(pageBar, 4000);   // the page may grow after its data arrives
  }

  function mapWheel(map, o) {
    o = o || {};
    var ml = !!(map && map.scrollZoom && map.getCanvasContainer);
    var lf = !ml && !!(map && map.scrollWheelZoom && map.getContainer);
    if (!ml && !lf) throw new Error("K.mapWheel: not a MapLibre or Leaflet map");
    var el = map.getContainer();
    var enable = function () {
      if (!desk.matches) return;
      if (ml) {
        if (map.cooperativeGestures && map.cooperativeGestures.isEnabled && map.cooperativeGestures.isEnabled()) map.cooperativeGestures.disable();
        map.scrollZoom.enable();
        if (o.rate !== false) { map.scrollZoom.setWheelZoomRate(1 / 110); map.scrollZoom.setZoomRate(1 / 50); }   // about 0.5 level per notch
      } else map.scrollWheelZoom.enable();
    };
    enable();
    // The widest view is the highest of: the map's own minimum zoom; `out` levels (default 3) wider than the widest
    // view the page itself has shown -- so a city map hands the wheel to the page after a few notches instead of
    // zooming out to the whole world first (the buttons still go further); and the zoom at which a wheel-down last
    // did nothing (maxBounds, a world that already fits the frame).
    var OUT = o.out != null ? o.out : 3, shown = null, userAt = -1e9;
    function note() {
      var z = map.getZoom();
      if (isFinite(z) && el.clientWidth > 50) shown = shown == null ? z : Math.min(shown, z);
    }
    note();
    ["mousedown", "mouseup", "touchstart", "touchend", "keydown", "wheel"].forEach(function (t) {
      el.addEventListener(t, function () { userAt = now(); }, { capture: true, passive: true });
    });
    map.on("moveend", function () { if (now() - userAt > 1200) note(); });   // a move the page made, not the reader
    var floor = null, last = null;
    function atMin() {
      var z = map.getZoom(), own = map.getMinZoom ? map.getMinZoom() : -Infinity;
      var min = o.minZoom != null ? o.minZoom : Math.max(own, shown != null ? shown - OUT : -Infinity);
      if (floor != null && z < floor - 0.05) floor = null;   // a button or a resize took the map wider: learn again
      if (z <= min + 0.02 || (floor != null && z <= floor + 0.02)) return true;
      var t = now();
      if (last && t - last.at > 450 && t - last.at < 4000 && Math.abs(z - last.z) < 0.001) { floor = z; last = null; return true; }
      if (!last || t - last.at > 450 || Math.abs(z - last.z) > 0.001) last = { at: t, z: z };
      return false;
    }
    var g = gate(el, { atMin: atMin, top: o.top });
    var wheelEl = ml ? map.getCanvasContainer() : el;   // where the library listens for the wheel
    el.addEventListener("wheel", function (e) {
      if (e.kMapWheel) return;               // our own forwarded copy, on its way to the library
      if (e.deltaY < 0) last = null;
      if (!g.mine(e)) { e.stopPropagation(); return; }   // not cancelled: the browser scrolls the page
      // A label, marker, chip or control drawn over the map as its own element: the library never hears a wheel
      // there, so the map would zoom in one spot and not in the next. Hand the step to the library.
      if (desk.matches && !wheelEl.contains(e.target) && !scrollsInside(e.target, el)) {
        e.preventDefault(); e.stopPropagation();
        var c = new WheelEvent("wheel", { deltaX: e.deltaX, deltaY: e.deltaY, deltaMode: e.deltaMode, clientX: e.clientX, clientY: e.clientY,
          screenX: e.screenX, screenY: e.screenY, ctrlKey: e.ctrlKey, shiftKey: e.shiftKey, altKey: e.altKey, metaKey: e.metaKey, bubbles: true, cancelable: true });
        c.kMapWheel = true;
        wheelEl.dispatchEvent(c);
      }
    }, { capture: true, passive: false });
    panels(o.panels);
    if (o.down !== false) down(el, o.down === true ? {} : o.down);
    barSoon(o);
    return g;
  }

  mapWheel.gate = function (el, o) { barSoon(o); return gate(el, o); };
  mapWheel.pageBar = pageBar;
  mapWheel.panels = panels;
  mapWheel.down = down;
  mapWheel.version = "1.3.0";
  K.mapWheel = mapWheel;
})();
