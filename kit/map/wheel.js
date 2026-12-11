/* Falconshire map wheel (no dependencies). One wheel behaviour for every map at any scale -- world, country, city.
   Desktop (hover + fine pointer): the wheel zooms the map as soon as the pointer is over it, with no click and no
   Ctrl, and the page is never trapped. Touch screens are left alone: each map keeps its own gestures.

   K.mapWheel(map, opts)       a MapLibre or Leaflet map. Returns {mine(e), dispose()}; calling it again for the same
                               container replaces the earlier one, and removing the map disposes it.
                               opts: panels (selector or elements that scroll beside the map), minZoom (treat this
                               zoom as the widest view), out (levels wider than the page's own widest view that the
                               wheel may go; default 3), rate (false keeps the map's own wheel speed), down (false: no
                               "more below" button; {bottom: px} moves it), bar (false: leave the page scrollbar
                               alone), top (px covered by a sticky header; found automatically)
   K.mapWheel.gate(el, opts)   a hand-made SVG or canvas map. Returns {mine(e), dispose()}: call mine first in your
                               wheel handler and leave the event alone (no preventDefault) when it answers false.
                               opts: atMin() -> true at the widest view, top, bar
   K.mapWheel.down(el, opts)   the "more below" button for a hand-made map (el: an HTML box around the map); returns
                               the button, which also has dispose()
   K.mapWheel.panels(list)     let side panels hand the wheel to the page at their ends

   The rules (design skill, maps.md "Interaction"):
   1. Over the map the wheel zooms at once.
   2. A wheel run that began on the page keeps scrolling the page while the pointer has not moved, so scrolling past
      a map never zooms it by accident.
   3. The map takes the wheel only when it is in view; until then the wheel finishes bringing it into view.
   4. At the widest view, wheel-down scrolls the page.
   5. A side panel scrolls inside itself and hands the wheel to the page at its top and bottom.
   6. The page scrollbar is 24 px wide and always drawn: the far right is where the reader moves the page.
      (Firefox draws its own width; it has no setting for a wider bar.)
   Served as one copy from https://tiles.falconshire.com/kit/wheel.js so a change here reaches every site. */
(function () {
  var K = window.K = window.K || {};
  if (K.mapWheel) return;

  var STREAK = 400;   // ms: wheel steps closer than this belong to one run
  var TOL = 12;       // px of slack when deciding whether the map is in view
  var desk = window.matchMedia ? matchMedia("(hover: hover) and (pointer: fine)") : { matches: true };
  var run = { at: -1e9, x: 0, y: 0 };   // the current page run: when its last step came, where the pointer was at its start
  var maps = [];

  function now() { return performance.now(); }
  // a wheel step that goes to the page; the pointer position is kept from the START of the run, so drifting a few
  // pixels per step still counts as moving away
  function toPage(e) {
    var t = now();
    // a new run, or the reader moved and went on scrolling the page: anchor here (a step over the map only reaches
    // this point while it is still within reach of the anchor, so drifting onto the map does not move it)
    if (t - run.at >= STREAK || Math.abs(e.screenX - run.x) >= 4 || Math.abs(e.screenY - run.y) >= 4) { run.x = e.screenX; run.y = e.screenY; }
    run.at = t;
    return false;
  }
  function inRun(e) {
    return now() - run.at < STREAK && Math.abs(e.screenX - run.x) < 4 && Math.abs(e.screenY - run.y) < 4;
  }
  // wheel steps anywhere outside a map start or continue a page run
  window.addEventListener("wheel", function (e) {
    for (var i = 0; i < maps.length; i++) if (maps[i].contains(e.target)) return;
    if (!e.ctrlKey) toPage(e);
  }, { capture: true, passive: true });

  function isDoc(s) { return s === document.scrollingElement || s === document.documentElement; }
  // the nearest thing that scrolls around the map: an ancestor box (the body too, when the document itself is
  // locked and the body scrolls), else the page
  function scroller(el) {
    for (var n = el.parentElement; n && n !== document.documentElement; n = n.parentElement) {
      var oy = getComputedStyle(n).overflowY;
      if ((oy === "auto" || oy === "scroll") && n.scrollHeight > n.clientHeight + 1 && !(n === document.body && isDoc(n))) return n;
    }
    return document.scrollingElement || document.documentElement;
  }
  function canScroll(el) {
    var s = scroller(el);
    if (isDoc(s)) {
      if (getComputedStyle(document.documentElement).overflowY === "hidden" || getComputedStyle(document.body).overflowY === "hidden") return false;
      return s.scrollHeight > window.innerHeight + 1;
    }
    return true;
  }
  // height covered by a sticky or fixed bar at the top of the window (a full-height app shell is not a bar)
  function topInset() {
    var n = document.elementFromPoint(Math.round(window.innerWidth / 2), 2);
    for (; n && n !== document.body && n !== document.documentElement; n = n.parentElement) {
      var p = getComputedStyle(n).position;
      if (p === "fixed" || p === "sticky") {
        var r = n.getBoundingClientRect();
        if (r.height <= window.innerHeight * 0.4) return Math.max(0, Math.round(r.bottom));
      }
    }
    return 0;
  }
  // the part of the window in which the map can be seen: under the sticky header, inside its scrolling box
  function viewport(el, inset) {
    var s = scroller(el), top = inset, bottom = window.innerHeight;
    if (!isDoc(s)) { var r = s.getBoundingClientRect(); top = Math.max(top, r.top); bottom = Math.min(bottom, r.bottom); }
    return { top: top, bottom: bottom };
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
    if (!el || el.nodeType !== 1) return { el: null, mine: function () { return true; }, dispose: function () {} };   // nothing to gate: never break the page
    if (maps.indexOf(el) < 0) maps.push(el);
    var scrolls = cached(function () { return canScroll(el); }, 600);
    var inset = cached(function () { return typeof o.top === "function" ? o.top() : o.top != null ? o.top : topInset(); }, 1000);
    return {
      el: el,
      mine: function (e) {
        if (!desk.matches) return true;                    // touch: the map's own code decides
        if (e.cancelable === false) return toPage(e);      // the browser is already scrolling with this step
        if (e.ctrlKey || e.metaKey) return true;           // a trackpad pinch, or a deliberate Ctrl + wheel
        var mode = e.deltaMode, dy = e.deltaY;             // mode first: Firefox reports line deltas only when it is read first
        if (!dy || Math.abs(e.deltaX) > Math.abs(dy)) return toPage(e);
        if (!scrolls()) return true;                       // nothing to scroll: the map is the page
        if (o.bar !== false) pageBar();                    // the page scrolls: make its bar easy to grab
        if (inRun(e)) return toPage(e);                    // rule 2
        var r = el.getBoundingClientRect(), v = viewport(el, inset());
        if (dy > 0) {
          if (r.bottom > v.bottom + TOL && r.top > v.top + TOL) return toPage(e);   // rule 3: the rest of the map is below
          if (o.atMin && o.atMin(e)) return toPage(e);                              // rule 4
        } else if (r.top < v.top - TOL && r.bottom < v.bottom - TOL) return toPage(e);   // rule 3: its top is above
        return mode >= 0;
      },
      dispose: function () { var i = maps.indexOf(el); if (i >= 0) maps.splice(i, 1); }
    };
  }

  // side panels: at their top and bottom the wheel carries on to the page (the browser does it once
  // overscroll-behavior is auto); off the desktop each panel gets back exactly what the site had set, so a phone's
  // bottom sheet does not start dragging the page
  function panels(list) {
    if (!list) return function () {};
    if (typeof list === "string") list = document.querySelectorAll(list);
    else if (list.nodeType) list = [list];
    list = Array.prototype.filter.call(list, function (n) { return n && n.style; });
    // several maps may share a panel: the site's own value is kept while any of them uses it, put back with the last
    list.forEach(function (n) {
      if (!n.kWheelUsers) { n.kWheelUsers = 0; n.kPrevOverscroll = n.style.overscrollBehaviorY || ""; }
      n.kWheelUsers++;
    });
    var apply = function () { list.forEach(function (n) { if (n.kWheelUsers) n.style.overscrollBehaviorY = desk.matches ? "auto" : n.kPrevOverscroll; }); };
    apply();
    if (desk.addEventListener) desk.addEventListener("change", apply);
    var freed = false;
    return function () {
      if (freed) return; freed = true;
      if (desk.removeEventListener) desk.removeEventListener("change", apply);
      list.forEach(function (n) {
        if (--n.kWheelUsers > 0) return;
        n.style.overscrollBehaviorY = n.kPrevOverscroll; n.kWheelUsers = 0; n.kPrevOverscroll = undefined;
      });
    };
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
  // A round "more below" button at the bottom of a map that fills most of the window, shown while the page continues
  // under it. Returns the button, which has dispose() (null when there is nowhere to put it).
  function down(el, o) {
    o = o || {};
    if (typeof el === "string") el = document.querySelector(el);
    if (!el || el.nodeType !== 1 || el.querySelector(":scope > .k-map-down")) return null;
    addCss();
    var zh = /^zh/i.test(document.documentElement.lang || el.lang || "zh");
    var b = document.createElement("button");
    b.type = "button"; b.className = "k-map-down"; b.hidden = true;
    b.setAttribute("aria-label", zh ? "向下看更多内容" : "More below the map");
    b.title = zh ? "下方还有内容" : "More below";
    b.innerHTML = '<svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true"><path d="M5 7.5l5 5 5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
    if (o.bottom != null) b.style.bottom = o.bottom + "px";
    var posWas = null;
    if (getComputedStyle(el).position === "static") { posWas = el.style.position; el.style.position = "relative"; }
    ["pointerdown", "mousedown", "dblclick", "touchstart", "wheel"].forEach(function (t) {
      b.addEventListener(t, function (e) { e.stopPropagation(); }, { passive: true });
    });
    var inset = function () { return typeof o.top === "function" ? o.top() : o.top != null ? o.top : topInset(); };
    b.addEventListener("click", function (e) {
      e.stopPropagation();
      var s = scroller(el), r = el.getBoundingClientRect(), v = viewport(el, inset());
      (isDoc(s) ? window : s).scrollBy({ top: Math.max(120, Math.round(r.bottom - v.top - 8)), behavior: "smooth" });
    });
    el.appendChild(b);
    var sync = function () {
      var s = scroller(el), r = el.getBoundingClientRect(), v = viewport(el, inset()), h = v.bottom - v.top;
      var below = isDoc(s) ? s.scrollHeight - (window.scrollY + window.innerHeight) : s.scrollHeight - (s.scrollTop + s.clientHeight);
      // shown while the map fills most of the view, its bottom edge is in the lower half, and the page goes on below
      b.hidden = !(canScroll(el) && below > 160 && r.height >= h * 0.55 && r.top < v.top + h * 0.35 &&
                   r.bottom <= v.bottom + 80 && r.bottom > v.top + h * 0.5);
    };
    var raf = 0, dead = false, tick = function () { if (!raf && !dead) raf = requestAnimationFrame(function () { raf = 0; sync(); }); };
    window.addEventListener("scroll", tick, { passive: true, capture: true });
    window.addEventListener("resize", tick);
    var ro = window.ResizeObserver ? new ResizeObserver(tick) : null;
    if (ro) ro.observe(document.documentElement);
    var t1 = setTimeout(sync, 0), t2 = setTimeout(sync, 1500);
    b.dispose = function () {
      if (dead) return;
      dead = true; clearTimeout(t1); clearTimeout(t2);
      window.removeEventListener("scroll", tick, { capture: true });
      window.removeEventListener("resize", tick);
      if (ro) ro.disconnect();
      if (b.parentNode) b.parentNode.removeChild(b);
      if (posWas != null && el.style.position === "relative") el.style.position = posWas;
    };
    return b;
  }

  // The page scrollbar on a page with a map: 24 px wide and always drawn, so it is easy to grab -- over the map the
  // wheel zooms, so the bar at the far right is where the reader goes to move the page (owner, 2026-12-11).
  // Colours follow the page: a dark page gets a dark track. Called again whenever a wheel step finds the page
  // scrolling, so a page that grows later still gets it.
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
    setTimeout(pageBar, 0); setTimeout(pageBar, 1500); setTimeout(pageBar, 4000);   // and again on any wheel step (see gate)
  }

  function mapWheel(map, o) {
    o = o || {};
    var ml = !!(map && map.scrollZoom && map.getCanvasContainer);
    var lf = !ml && !!(map && map.scrollWheelZoom && map.getContainer);
    if (!ml && !lf) throw new Error("K.mapWheel: not a MapLibre or Leaflet map");
    var el = map.getContainer();
    if (el.kMapWheel) el.kMapWheel.dispose();   // the page built a new map in the same box
    if (desk.matches) {
      if (ml) {
        // Mouse input never needs Ctrl. (MapLibre has one switch for wheel and touch, so on a touch laptop one finger
        // on the map now moves the map; phones and tablets are not touched.)
        if (map.cooperativeGestures && map.cooperativeGestures.isEnabled && map.cooperativeGestures.isEnabled()) map.cooperativeGestures.disable();
        map.scrollZoom.enable();
        if (o.rate !== false) { map.scrollZoom.setWheelZoomRate(1 / 110); map.scrollZoom.setZoomRate(1 / 50); }   // about 0.5 level per notch
      } else map.scrollWheelZoom.enable();
    }
    // The widest view is the highest of: the map's own minimum zoom; `out` levels (default 3) wider than the widest
    // view the page itself has shown -- so a city map hands the wheel to the page after a few notches instead of
    // zooming out to the whole world first (the buttons still go further); and the zoom at which an accepted
    // wheel-down did nothing at all (maxBounds, a world that already fits the frame).
    var OUT = o.out != null ? o.out : 3, shown = null, userAt = -1e9, floor = null, last = null;
    function note() {
      var z = map.getZoom();
      if (isFinite(z) && el.clientWidth > 50) shown = shown == null ? z : Math.min(shown, z);
    }
    note();
    var acts = ["mousedown", "mouseup", "touchstart", "touchend", "keydown", "wheel"];
    function onAct() { userAt = now(); }
    acts.forEach(function (t) { el.addEventListener(t, onAct, { capture: true, passive: true }); });
    function onMoveEnd() { if (now() - userAt > 1200) note(); }   // a move the page made, not the reader
    // MapLibre fires zoom events even when maxBounds or the frame hold it at the same zoom, so only a real change counts
    function onZoom() { if (last && Math.abs(map.getZoom() - last.z) > 0.001) last.moved = true; }
    function onGot() { if (last) last.got = true; }   // the step reached the library (a control or button may swallow it)
    function onResize() { floor = null; last = null; if (shown == null) note(); }
    map.on("moveend", onMoveEnd); map.on("zoom", onZoom); map.on("resize", onResize);
    function atMin() {
      if (shown == null) note();
      var z = map.getZoom(), own = map.getMinZoom ? map.getMinZoom() : -Infinity;
      var min = Math.max(own, o.minZoom != null ? o.minZoom : shown != null ? shown - OUT : -Infinity);
      if (floor != null && z < floor - 0.05) floor = null;   // a button took the map wider: learn again
      if (z <= min + 0.02 || (floor != null && z <= floor + 0.02)) return true;
      var t = now();
      // the last wheel-down reached the library, long enough ago, and the map has not zoomed at all since: it is stuck
      if (last && last.got && !last.moved && t - last.at > 450 && t - last.at < 4000 && Math.abs(z - last.z) < 0.001) { floor = z; last = null; return true; }
      if (!last || last.moved || t - last.at > 450) last = { at: t, z: z, moved: false, got: false };
      return false;
    }
    var g = gate(el, { atMin: atMin, top: o.top, bar: o.bar });
    var wheelEl = ml ? map.getCanvasContainer() : el;   // where the library listens for the wheel
    function onWheel(e) {
      if (e.kMapWheel) return;               // our own forwarded copy, on its way to the library
      if (!desk.matches) return;
      var mode = e.deltaMode, dy = e.deltaY;
      // a list drawn inside the map scrolls itself (and chains to the page at its end); the library must not zoom
      if (scrollsInside(e.target, el)) { toPage(e); e.stopPropagation(); return; }
      if (dy < 0) last = null;
      if (!g.mine(e)) { e.stopPropagation(); return; }   // not cancelled: the browser scrolls the page
      // A label, marker, chip or control drawn over the map as its own element: the library never hears a wheel
      // there, so the map would zoom in one spot and not in the next. Hand the step to the library.
      if (!wheelEl.contains(e.target) && wheelEl.isConnected) {
        e.preventDefault(); e.stopPropagation();
        var c = new WheelEvent("wheel", { deltaX: e.deltaX, deltaY: dy, deltaMode: mode, clientX: e.clientX, clientY: e.clientY,
          screenX: e.screenX, screenY: e.screenY, ctrlKey: e.ctrlKey, shiftKey: e.shiftKey, altKey: e.altKey, metaKey: e.metaKey, bubbles: true, cancelable: true });
        c.kMapWheel = true;
        wheelEl.dispatchEvent(c);
      }
    }
    el.addEventListener("wheel", onWheel, { capture: true, passive: false });
    wheelEl.addEventListener("wheel", onGot, { passive: true });
    var freePanels = panels(o.panels);
    var dn = o.down && o.down !== true ? o.down : {};
    var btn = o.down !== false ? down(el, { bottom: dn.bottom, top: dn.top != null ? dn.top : o.top }) : null;
    barSoon(o);
    var gone = false, gone_ev = ml ? "remove" : "unload";
    g.dispose = function () {
      if (gone) return; gone = true;
      el.removeEventListener("wheel", onWheel, { capture: true });
      wheelEl.removeEventListener("wheel", onGot);
      acts.forEach(function (t) { el.removeEventListener(t, onAct, { capture: true }); });
      try { map.off("moveend", onMoveEnd); map.off("zoom", onZoom); map.off("resize", onResize); map.off(gone_ev, g.dispose); } catch (err) {}
      freePanels(); if (btn) btn.dispose();
      var i = maps.indexOf(el); if (i >= 0) maps.splice(i, 1);
      if (el.kMapWheel === g) el.kMapWheel = null;
    };
    el.kMapWheel = g;
    map.once(gone_ev, g.dispose);   // the page removed the map (single-page apps rebuild maps)
    return g;
  }

  mapWheel.gate = function (el, o) { var g = gate(el, o); if (g.el) barSoon(o); return g; };
  mapWheel.pageBar = pageBar;
  mapWheel.panels = panels;
  mapWheel.down = down;
  mapWheel.version = "1.4.2";
  K.mapWheel = mapWheel;
})();
