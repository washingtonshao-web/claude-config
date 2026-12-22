/* Falconshire kit: page behaviours every site shares. ONE hosted copy, https://tiles.falconshire.com/kit/page.js,
   so a fix reaches every site (rules: design skill types.md, maps.md, film.md; calls: kit-reference.md).

   K.detail   one contract for anything that opens an item: the address names it, Esc and browser Back close it,
              a click outside closes a card or drawer or drops a phone sheet; empty map returns a panel to its list
   K.view     a Leaflet or MapLibre map's view in the address (#item@zoom/lat/lng)
   K.sheet    phone bottom sheet with three rests (peek, half, full); a tap or pan on the map drops it to the peek
   K.theater  full-window film player
   Library    the small Saturn before the site's name, back to the Website Library (see "the way back" at the end)
   With the kit's v1.js on the page, a k-drawer also closes on a click outside it.
   Everything is opt-in except the drawer upgrade, [data-k-play], the Library mark and the one-minute count at the end;
   a page without these calls is left alone. */
(function () {
  "use strict";
  var K = window.K = window.K || {};
  if (K.page && K.page.version) return;
  K.page = { version: "1.4.0" };

  var ctrls = [], stack = [];

  /* ---------- address: #<item>@<zoom>/<lat>/<lng> ---------- */
  var VIEW = /^(.*?)(?:@(-?\d+(?:\.\d+)?\/-?\d+(?:\.\d+)?\/-?\d+(?:\.\d+)?))?$/;
  function parseHash() {
    var h = location.hash.slice(1);
    try { h = decodeURIComponent(h); } catch (e) {}
    var m = VIEW.exec(h) || [];
    return { item: m[1] || "", view: m[2] || "" };
  }
  function writeHash(item, view, push, state) {
    var h = encodeURIComponent(item).replace(/%3D/gi, "=").replace(/%2F/gi, "/") + (view ? "@" + view : "");
    var url = location.pathname + location.search + (h ? "#" + h : "");
    try { history[push ? "pushState" : "replaceState"](state === undefined ? null : state, "", url); } catch (e) {}
  }
  function withFlag(flag) {
    var s = {}, old = history.state, k;
    if (old && typeof old === "object") for (k in old) if (Object.prototype.hasOwnProperty.call(old, k)) s[k] = old[k];
    if (flag) s.kDetail = flag; else delete s.kDetail;
    return s;
  }
  function ownerOf(item) {
    var owner = null, id = null, bare = null;
    if (!item) return { owner: null, id: null };
    ctrls.forEach(function (c) {
      if (c.prefix && item.indexOf(c.prefix) === 0) { owner = c; id = item.slice(c.prefix.length); }
      else if (!c.prefix && !bare) bare = c;
    });
    if (!owner && bare) { owner = bare; id = item; }
    return { owner: owner, id: id };
  }
  function route() {
    var o = ownerOf(parseHash().item);
    ctrls.slice().forEach(function (c) { c._sync(c === o.owner ? o.id : null); });
  }
  // Closing a detail goes Back, and Back restores the scroll the entry was opened at: keep the reader where they are.
  var keepY = null, userY = window.scrollY;
  window.addEventListener("scroll", function () { if (keepY == null) userY = window.scrollY; }, { passive: true });
  function pin() { if (keepY != null && window.scrollY !== keepY) window.scrollTo(0, keepY); }
  function scrollMode(m) { try { if ("scrollRestoration" in history) history.scrollRestoration = m; } catch (e) {} }
  window.addEventListener("popstate", function () {
    var was = stack.length > 0, y = userY;
    route();
    // a detail closed by Back, Esc, x or a click outside: the address names nothing now. A same-page anchor (#s3) also
    // closes it, but there the browser's own jump is the point, so it is left alone (1.1.10)
    if (was && !stack.length && !parseHash().item) {
      keepY = y; pin();
      requestAnimationFrame(function () { pin(); requestAnimationFrame(function () {
        pin(); keepY = null; userY = window.scrollY; if (!stack.length) scrollMode("auto"); }); });
    }
    ctrls.slice().forEach(function (c) { c._settled(); });
    if (afterBack) { var f = afterBack; afterBack = null; if (Date.now() - f.at < 1000) f(); }
  });
  var afterBack = null;                         // a link clicked outside an open card: followed once the card's Back is done

  /* ---------- what keeps a surface open ---------- */
  function busy(el) {
    if (!el) return false;
    var media = el.querySelectorAll("video,audio"), i;
    for (i = 0; i < media.length; i++) if (!media[i].paused && !media[i].ended && !media[i].muted) return true;
    var fields = el.querySelectorAll("input:not([type=checkbox]):not([type=radio]):not([type=button]):not([type=submit]),textarea");
    for (i = 0; i < fields.length; i++) if (fields[i].value !== fields[i].defaultValue) return true;
    var a = document.activeElement;
    if (a && el.contains(a) && (a.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)) && a.type !== "search") return true;
    var sel = window.getSelection && window.getSelection();
    if (sel && !sel.isCollapsed && sel.anchorNode && el.contains(sel.anchorNode)) return true;
    return false;
  }
  function inside(el, node, extra) {
    if (!node || !el) return false;
    if (el.contains(node)) return true;
    if (extra && node.closest) { try { if (node.closest(extra)) return true; } catch (e) {} }
    return false;
  }

  /* ---------- K.detail ---------- */
  var OUTSIDE = { card: "close", drawer: "close", sheet: "collapse", panel: "map", player: "none" };
  K.detail = function (o) {
    o = o || {};
    var el = typeof o.el === "string" ? document.querySelector(o.el) : o.el;
    var c = { el: el, current: null, prefix: o.prefix || "", _gen: 0 };
    var from = null, closing = false, pending = null;
    function kind() { return (typeof o.kind === "function" ? o.kind() : o.kind) || "card"; }
    function mark() { if (c.el) c.el.setAttribute("data-k-detail", kind()); }
    c.kind = kind;
    c.outside = function () { return (typeof o.outside === "function" ? o.outside() : o.outside) || OUTSIDE[kind()] || "none"; };
    c.inside = o.inside || null;
    c.collapse = function () { if (o.collapse) o.collapse(); };
    c.guarded = function () { return (o.guard && o.guard()) || busy(c.el); };
    mark();

    function show(id, restored) {
      if (o.show && o.show(id, { restored: !!restored, from: from }) === false) return false;
      c.current = id; c._gen++;
      mark();
      if (c.el) c.el.setAttribute("data-k-item-open", id);
      var i = stack.indexOf(c); if (i >= 0) stack.splice(i, 1);
      stack.push(c);
      if (o.url !== false) scrollMode("manual");   // WebKit restores scroll after popstate; manual stops it at the source
      return true;
    }
    function hide() {
      var was = c.current;
      if (was == null) return;
      c.current = null; c._gen++;
      if (c.el) c.el.removeAttribute("data-k-item-open");
      var i = stack.indexOf(c); if (i >= 0) stack.splice(i, 1);
      if (!stack.length) setTimeout(function () { if (!stack.length && keepY == null) scrollMode("auto"); }, 100);
      if (o.hide) o.hide(was);
      var f = from; from = null;
      if (f && f.focus && document.contains(f)) { try { f.focus({ preventScroll: true }); } catch (e) {} }
    }
    function mine() { var w = ownerOf(parseHash().item); return w.owner === c && w.id === c.current; }

    c.open = function (id, opts) {
      id = String(id);
      if (closing) { pending = { id: id, opts: opts }; return; }
      if (c.current === id) {
        if (kind() === "panel") c._gen++;   // a canvas hit on the selected region is not empty map
        return;
      }
      var switching = c.current != null;
      if (!switching) from = (opts && opts.from) || document.activeElement;
      if (!show(id, false)) return;
      if (o.url === false) return;
      if (switching) writeHash(c.prefix + id, parseHash().view, false, withFlag(history.state && history.state.kDetail));
      else writeHash(c.prefix + id, parseHash().view, true, withFlag("pushed"));
    };
    c.close = function () {
      if (c.current == null || closing) return;
      if (o.url !== false && history.state && history.state.kDetail === "pushed" && mine()) {
        closing = true;
        history.back();           // popstate hides it; Forward opens it again
        setTimeout(function () { if (closing) { closing = false; hide(); } }, 600);   // a browser that swallowed the Back
        return;
      }
      var wasMine = o.url !== false && mine();
      hide();
      if (wasMine) writeHash("", parseHash().view, false, withFlag(null));
    };
    c.restore = function () {
      var w = ownerOf(parseHash().item);
      if (w.owner === c && w.id && c.current !== w.id && show(w.id, true) && o.url !== false && !(history.state && history.state.kDetail)) {
        // a link straight to an item: put the page itself under it, so Back closes the item and stays on the site
        var v = parseHash().view;
        writeHash("", v, false, withFlag(null));
        writeHash(c.prefix + w.id, v, true, withFlag("pushed"));
      }
      return c.current;
    };
    c._sync = function (id) {
      if (id == null || id === "") { hide(); return; }
      if (c.current === id) return;
      if (!show(id, true)) hide();
    };
    c._settled = function () {
      closing = false;
      if (pending) { var p = pending; pending = null; c.open(p.id, p.opts); }
    };
    c.dispose = function () {
      var i = ctrls.indexOf(c); if (i >= 0) ctrls.splice(i, 1);
      i = stack.indexOf(c); if (i >= 0) stack.splice(i, 1);
    };
    ctrls.push(c);
    if (o.restore !== false) setTimeout(c.restore, 0);
    return c;
  };

  /* ---------- a click outside: press and release both outside, almost no movement ---------- */
  var down = null, drawerGen = 0, wrapped = false;
  function wrapKit() {
    if (wrapped || !window.kit || !window.kit.openDrawer) return;
    wrapped = true;
    var open = window.kit.openDrawer;
    window.kit.openDrawer = function (id) { drawerGen++; return open.apply(this, arguments); };
  }
  function openDrawer() { return document.querySelector(".k-drawer[data-open='true']"); }
  function mapGround(t) {
    if (!t || !t.closest || t.closest(CONTROL + ",a,header,nav,[data-k-item],[data-k-open],[data-k-play],[data-k-view-touch]," +
        ".k-map__controls,[role=toolbar],.marker,.pin,.popup,.maplibregl-ctrl,.mapboxgl-ctrl,.leaflet-control,.maplibregl-marker,.mapboxgl-marker," +
        ".leaflet-marker-icon,.leaflet-interactive,.maplibregl-popup,.mapboxgl-popup,.leaflet-popup")) return null;
    var map = t.closest(".k-map," + MAPSEL);
    if (!map) return null;
    if (t === map || t.matches("canvas,svg,.leaflet-tile,.leaflet-pane,.maplibregl-canvas-container,.mapboxgl-canvas-container")) return map;
    // SVG maps may put a sea rectangle or raster tiles under the selectable regions.
    if (t.matches("svg rect,svg image")) {
      var r = t.getBoundingClientRect();
      if (r.width >= 128 && r.height >= 128) return map;
    }
    return null;
  }
  function afterClick(fn, touch) {
    var done = false;
    function run() { if (done) return; done = true; document.removeEventListener("click", onClick, true); fn(); }
    function onClick() { setTimeout(run, 0); }      // after the page's own click handlers
    document.addEventListener("click", onClick, true);
    // no click followed: a prevented touch, or WebKit, which sends no click for a tap on plain text. 150 ms keeps the
    // response inside the 150 ms target there (research builder measured 409 ms); a mouse always gets its click.
    setTimeout(run, touch ? 150 : 400);
  }
  document.addEventListener("pointerdown", function (e) {
    wrapKit();
    var root = document.documentElement;
    if (e.clientX >= root.clientWidth || e.clientY >= root.clientHeight) { down = null; return; }   // the page scrollbar
    down = { x: e.clientX, y: e.clientY, t: e.target, touch: e.pointerType !== "mouse", drawer: openDrawer(), dgen: drawerGen,
             gens: stack.map(function (c) { return [c, c._gen]; }) };
  }, true);
  document.addEventListener("pointercancel", function () { down = null; }, true);
  document.addEventListener("pointermove", function (e) {
    if (!down) return;
    var lim = down.touch ? 10 : 3;
    if (Math.abs(e.clientX - down.x) > lim || Math.abs(e.clientY - down.y) > lim) down.dragged = true;
  }, true);
  document.addEventListener("pointerup", function (e) {
    var d = down; down = null;
    if (!d || e.button > 0) return;
    var lim = d.touch ? 10 : 3;
    if (Math.abs(e.clientX - d.x) > lim || Math.abs(e.clientY - d.y) > lim) return;
    var up = e.target;
    var topc = stack[stack.length - 1];
    if (topc && topc.current != null && topc.kind() === "player") return;   // a player covers the window: nothing under it reacts
    d.gens.forEach(function (pair) {
      var c = pair[0], gen = pair[1], how = c.outside();
      if (c !== topc || how === "none" || c.current == null) return;
      if (inside(c.el, d.t, c.inside) || inside(c.el, up, c.inside)) return;
      if (how === "map") {
        var ground = mapGround(up);
        if (d.dragged || !ground || ground !== mapGround(d.t)) return;
      }
      afterClick(function () {
        if (c.current == null || c._gen !== gen || c.guarded()) return;   // the click opened something else, or the card is in use
        if (how === "collapse") { c.collapse(); return; }
        // the card's close goes Back, which cancels a link's own navigation: follow a link that leaves the page after it
        var link = up.closest && up.closest("a[href]");
        if (link && !link.target && !link.hasAttribute("download") && !e.ctrlKey && !e.metaKey && !e.shiftKey &&
            link.href.split("#")[0] !== location.href.split("#")[0]) { afterBack = function () { location.assign(link.href); }; afterBack.at = Date.now(); }
        c.close();
      }, d.touch);
    });
    var dr = d.drawer;
    if (dr && window.kit && window.kit.closeDrawers && !dr.contains(d.t) && !dr.contains(up) &&
        !(up.closest && up.closest("[data-k-open],.k-scrim"))) {
      afterClick(function () {
        if (drawerGen !== d.dgen || openDrawer() !== dr || busy(dr)) return;
        window.kit.closeDrawers();
      }, d.touch);
    }
  }, true);
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape" || e.defaultPrevented || document.fullscreenElement) return;
    var c = stack[stack.length - 1];
    if (c && c.current != null) { e.preventDefault(); c.close(); }
  });

  /* ---------- K.view: the map's view in the address ---------- */
  K.view = function (map, o) {
    o = o || {};
    var leaflet = typeof map.setView === "function" && typeof map.jumpTo !== "function";
    var box = map.getContainer ? map.getContainer() : null, touched = false, timer = null, last = "";
    function get() {
      var c = map.getCenter(), z = map.getZoom(), p = Math.max(2, Math.ceil(z / 3) + 1);
      return (Math.round(z * 10) / 10) + "/" + (+c.lat).toFixed(p) + "/" + (+c.lng).toFixed(p);
    }
    function set(v) {
      var m = String(v).split("/").map(Number);
      if (m.length !== 3 || m.some(isNaN)) return false;
      if (leaflet) map.setView([m[1], m[2]], m[0], { animate: false });
      else map.jumpTo({ center: [m[2], m[1]], zoom: m[0] });
      last = v;
      return true;
    }
    function touch() { touched = true; }
    function moved() {
      if (!touched) return;        // the page's own opening fit does not rewrite the address
      clearTimeout(timer);
      timer = setTimeout(function () { last = get(); writeHash(parseHash().item, last, false, history.state); }, o.delay || 250);
    }
    function pop() { var v = parseHash().view; if (v && v !== last) set(v); }
    var start = parseHash().view, restored = start ? set(start) : false;
    // A visitor's own move counts from inside the map, its wrapper (.k-map / [data-k-map]), the page's own
    // controls (o.controls: elements or a selector) or anything marked [data-k-view-touch]: +/−/复位 usually sit outside the map box.
    var wrap = box && box.parentElement && box.parentElement.closest ? box.parentElement.closest(".k-map,[data-k-map]") : null;
    function ours(t) {
      if (!t || !t.closest) return false;
      if (box && box.contains(t)) return true;
      if (wrap && wrap.contains(t)) return true;
      if (t.closest("[data-k-view-touch],.k-map__controls")) return true;
      var c = o.controls;
      if (typeof c === "string") return !!t.closest(c);
      if (c && c.length !== undefined) { for (var i = 0; i < c.length; i++) if (c[i] && c[i].contains(t)) return true; }
      else if (c && c.contains) return c.contains(t);
      return false;
    }
    function onInput(e) { if (ours(e.target)) touched = true; }
    if (box) ["pointerdown", "wheel", "keydown", "touchstart", "click"].forEach(function (n) { document.addEventListener(n, onInput, { passive: true, capture: true }); });
    else touched = true;
    map.on("moveend", moved);
    window.addEventListener("popstate", pop);
    return { get: get, set: set, restored: restored, touch: touch,
             dispose: function () { clearTimeout(timer); if (map.off) map.off("moveend", moved); window.removeEventListener("popstate", pop);
               ["pointerdown", "wheel", "keydown", "touchstart", "click"].forEach(function (n) { document.removeEventListener(n, onInput, { capture: true }); }); } };
  };

  /* ---------- K.sheet: phone bottom sheet, three rests ----------
     A tap on the handle steps peek → half → full → peek; a drag settles on the nearest rest (a flick goes one rest on).
     A tap or a pan on the map drops it to the peek. Half always shows the pinned head plus at least `halfRows` rows. */
  var MAPSEL = "[data-k-map],.maplibregl-map,.mapboxgl-map,.leaflet-container";
  var CONTROL = "a[href],button,input,select,textarea,label,summary,[contenteditable=''],[contenteditable=true],[role=button],[role=tab],[role=link]";
  K.sheet = function (el, o) {
    el = typeof el === "string" ? document.querySelector(el) : el;
    o = o || {};
    if (!el) return null;
    var mq = window.matchMedia(o.media || "(max-width: 719px)");
    var handle = (o.handle && el.querySelector(o.handle)) || el.querySelector("[data-k-sheet-handle]") || el.firstElementChild || el;
    var body = (o.body && el.querySelector(o.body)) || el.querySelector("[data-k-sheet-body]");
    var order = ["peek", "half", "full"], rest = o.start || "peek", drag = null, on = false, moves = 0, stepped = 0;
    var calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    function vh() { return window.innerHeight; }
    function q(x) { return !x ? null : typeof x === "string" ? (el.querySelector(x) || document.querySelector(x)) : x.nodeType === 1 ? x : null; }
    function offTop(node) { return node.getBoundingClientRect().top - el.getBoundingClientRect().top; }   // both carry the same transform
    function inFlow(n) { if (n.nodeType !== 1) return false; var s = getComputedStyle(n); return s.display !== "none" && s.position !== "absolute" && s.position !== "fixed"; }
    function after(node) {          // px of what follows a box inside the sheet (a footer under the list)
      var foot = 0, n = node, s;
      for (; n && n !== el; n = n.parentElement)
        for (s = n.nextElementSibling; s; s = s.nextElementSibling) if (inFlow(s)) {
          var cs = getComputedStyle(s);
          foot += s.offsetHeight + (parseFloat(cs.marginTop) || 0) + (parseFloat(cs.marginBottom) || 0);
        }
      return Math.round(foot);
    }
    function chrome() {             // px the sheet spends above and below its scrolling body
      if (!body || !el.contains(body) || body === el) return { head: handle !== el ? handle.offsetHeight : 0, foot: 0 };
      return { head: Math.max(0, Math.round(offTop(body))), foot: after(body) };
    }
    function need(n) {              // px of sheet that shows its head, n list rows and whatever sits under the list
      var r = body ? [].slice.call(body.querySelectorAll(o.row || "[data-k-item]")).filter(function (e) { return e.offsetHeight > 0; }).slice(0, 4) : [];
      if (!r.length) { var c = chrome(); return c.head + c.foot + n * 56 + 8; }
      var list = r[0].parentElement;   // the box that scrolls the rows: the body, or a list inside it
      while (list && list !== body && !/(auto|scroll)/.test(getComputedStyle(list).overflowY)) list = list.parentElement;
      list = list || body;
      var top = r[0].getBoundingClientRect().top - list.getBoundingClientRect().top + list.scrollTop;
      var tops = r.map(function (e) { return e.getBoundingClientRect().top; }), steps = [], i;
      for (i = 1; i < tops.length; i++) if (tops[i] - tops[i - 1] > 4) steps.push(tops[i] - tops[i - 1]);
      steps.sort(function (x, y) { return x - y; });
      var h1 = r[0].offsetHeight, step = steps.length ? steps[Math.floor(steps.length / 2)] : h1;   // rows may be spaced wider than they are tall
      return Math.round(offTop(list) + after(list) + Math.max(0, top) + (n - 1) * Math.min(160, step) + Math.min(160, h1) + 8);
    }
    function peekPx(h) {
      var cap = Math.round(h * 0.4), mark = typeof o.peek === "number" ? null : q(o.peek) || el.querySelector("[data-k-sheet-peek]");
      if (mark && mark.offsetHeight) return Math.min(cap, Math.round(offTop(mark) + mark.offsetHeight));
      if (typeof o.peek === "number") return Math.min(o.peek, Math.round(h * 0.3));
      if (handle !== el && handle.offsetHeight >= 56) return Math.min(cap, Math.round(offTop(handle) + handle.offsetHeight));   // the whole head shows
      return Math.min(112, Math.round(h * 0.3));
    }
    function shown(r) {             // px of the sheet in view at a rest
      var h = vh(), full = Math.round(h * (o.full || 0.92));
      if (r === "full") return full;
      if (r !== "half") return peekPx(h);
      var px = Math.round(h * (o.half || 0.5)), n = o.halfRows === undefined ? 3 : o.halfRows;
      if (n && body) {             // the head must not eat the working height: n rows show under it
        px = Math.max(px, Math.min(need(n), Math.round(h * 0.75)));
      }
      return Math.min(px, full - 24);
    }
    function place(px, animate) {
      el.style.transition = animate && !calm ? "transform .26s cubic-bezier(.2,.8,.2,1)" : "none";
      el.style.transform = "translateY(" + Math.round(shown("full") - px) + "px)";
      if (body) { var c = chrome(); body.style.maxHeight = Math.max(0, Math.round(px - c.head - c.foot)) + "px"; }   // the last row can be scrolled into view
    }
    function apply(animate) {
      if (!on) return;
      el.style.height = shown("full") + "px";
      place(shown(rest), animate);
      el.setAttribute("data-k-rest", rest);
    }
    function to(r, quiet) {
      if (order.indexOf(r) < 0) return;
      moves++;
      var changed = r !== rest; rest = r; api.rest = r;
      apply(true);
      if (changed && !quiet) el.dispatchEvent(new CustomEvent("k:sheet", { bubbles: true, detail: { rest: r } }));
    }
    function grabby(c) {            // a button that spans the bar (or says so) is the grab bar itself; fields never are
      if (/^(INPUT|SELECT|TEXTAREA)$/.test(c.tagName) || c.isContentEditable) return false;
      return c.hasAttribute("data-k-sheet-grab") || c.offsetWidth >= handle.offsetWidth * 0.6;
    }
    function start(e) {
      if (!on || (e.button && e.button > 0)) return;
      var c = e.target && e.target.closest && e.target.closest(CONTROL);
      if (c && c !== handle && handle.contains(c) && !grabby(c)) return;   // a button or the search box in the head is not the grab bar
      drag = { y: e.clientY, px: shown(rest), t: Date.now(), moved: 0, lastY: e.clientY, lastT: Date.now(), v: 0 };
      try { handle.setPointerCapture(e.pointerId); } catch (err) {}
    }
    function move(e) {
      if (!drag) return;
      var dy = e.clientY - drag.y, now = Date.now();
      drag.moved = Math.max(drag.moved, Math.abs(dy));
      if (now > drag.lastT) drag.v = (e.clientY - drag.lastY) / (now - drag.lastT);
      drag.lastY = e.clientY; drag.lastT = now;
      if (drag.moved > 4) { place(Math.max(shown("peek"), Math.min(shown("full"), drag.px - dy)), false); e.preventDefault(); }
    }
    function end(e) {
      var d = drag; drag = null;
      if (!d) return;
      var i = order.indexOf(rest);
      if (d.moved <= 4) { stepped = Date.now(); to(order[(i + 1) % 3]); return; }   // a tap on the handle steps it: peek → half → full → peek
      var px = d.px - (e.clientY - d.y), best = rest, gap = Infinity;
      if (Math.abs(d.v) > 0.5) best = order[Math.max(0, Math.min(2, i + (d.v < 0 ? 1 : -1)))];
      else order.forEach(function (r) { var g = Math.abs(shown(r) - px); if (g < gap) { gap = g; best = r; } });
      to(best);
    }
    function sync() {
      on = mq.matches;
      if (on && !body) {           // no body named: the scrolling box that holds the most rows in view is the list
        var best = 0;
        [].forEach.call(el.querySelectorAll("*"), function (n) {
          if (!/(auto|scroll)/.test(getComputedStyle(n).overflowY)) return;
          var k = [].filter.call(n.querySelectorAll(o.row || "[data-k-item]"), function (r) { return r.offsetHeight > 0; }).length;
          if (k > best) { best = k; body = n; }
        });
      }
      if (on) {
        el.style.position = "fixed"; el.style.left = "0"; el.style.right = "0"; el.style.bottom = "0"; el.style.top = "auto";
        el.style.willChange = "transform"; handle.style.touchAction = "none"; handle.setAttribute("data-k-sheet-handle", "");
        if (body) { body.style.overflowY = "auto"; body.style.overscrollBehavior = "contain"; }
        apply(false);
      } else {
        ["position", "left", "right", "bottom", "top", "height", "transform", "transition", "willChange"].forEach(function (p) { el.style[p] = ""; });
        handle.style.touchAction = "";
        if (body) { body.style.maxHeight = ""; body.style.overflowY = ""; body.style.overscrollBehavior = ""; }
        el.removeAttribute("data-k-rest");
      }
    }
    handle.addEventListener("pointerdown", start);
    handle.addEventListener("pointermove", move);
    handle.addEventListener("pointerup", end);
    handle.addEventListener("pointercancel", function () { drag = null; apply(true); });
    // A click listener makes the bar itself the tap target: WebKit (iOS Safari) otherwise moves a tap near the sheet's
    // top edge onto the map above it. The click that follows a step stops here, so nothing under or around acts on it.
    handle.addEventListener("click", function (e) { if (on && Date.now() - stepped < 600) { stepped = 0; e.stopPropagation(); } });
    window.addEventListener("resize", function () { apply(false); });
    if (mq.addEventListener) mq.addEventListener("change", sync); else if (mq.addListener) mq.addListener(sync);

    /* a tap or a pan on the map drops the sheet to the peek (maps.md); a tap that opens or switches an item leaves it */
    var g = null;
    function onMap(t) {
      if (!t || !t.closest || el.contains(t)) return false;
      var m = q(o.map);
      if (m) return m.contains(t);
      if (t.closest(MAPSEL)) return true;
      if (document.querySelector(MAPSEL)) return false;
      return !t.closest("header,nav,[role=banner],[role=navigation],input,select,textarea,[contenteditable]");   // a hand-drawn map: anything but the bar and fields
    }
    function gens() { var s = 0; ctrls.forEach(function (c) { s += c._gen; }); return s; }
    function drop() { if (on && rest !== "peek") to("peek"); }
    if (o.outside !== false) {
      document.addEventListener("pointerdown", function (e) {
        if (!on || rest === "peek" || (e.button && e.button > 0) || !e.isPrimary || !onMap(e.target)) { g = null; return; }
        g = { x: e.clientX, y: e.clientY, id: e.pointerId, moves: moves, gens: gens(), href: location.href, panned: false, lim: e.pointerType === "mouse" ? 3 : 10 };
      }, true);
      document.addEventListener("pointermove", function (e) {
        if (!g || g.panned || e.pointerId !== g.id) return;
        if (Math.abs(e.clientX - g.x) > g.lim || Math.abs(e.clientY - g.y) > g.lim) { g.panned = true; drop(); }
      }, true);
      document.addEventListener("pointercancel", function (e) { if (g && e.pointerId === g.id) g = null; }, true);   // the page took the finger to scroll
      document.addEventListener("pointerup", function (e) {
        var d = g; g = null;
        if (!d || d.panned || e.pointerId !== d.id) return;
        if (Math.abs(e.clientX - d.x) > d.lim || Math.abs(e.clientY - d.y) > d.lim) { drop(); return; }
        afterClick(function () {   // after the page's own click: a mark that opened or switched an item keeps the height
          if (moves !== d.moves || gens() !== d.gens || location.href.split("#")[0] !== d.href.split("#")[0]) return;
          var a = parseHash().item, b = (VIEW.exec(d.href.split("#")[1] || "") || [])[1] || "";
          try { b = decodeURIComponent(b); } catch (err) {}
          if (a !== b) return;
          drop();
        }, e.pointerType !== "mouse");
      }, true);
    }
    var api = { el: el, rest: rest, to: to, active: function () { return on; }, px: function (r) { return on ? shown(r || rest) : 0; } };
    sync();
    return api;
  };

  /* ---------- K.theater: full-window film player ---------- */
  var theater = null;
  var THEATER_CSS =
    ".k-theater{position:fixed;inset:0;z-index:2147483000;background:#000;display:flex;align-items:center;justify-content:center;overscroll-behavior:contain}" +
    ".k-theater[hidden]{display:none}" +
    ".k-theater video{width:100vw;height:100vh;height:100dvh;max-width:none;object-fit:contain;background:#000;display:block}" +
    ".k-theater__top{position:absolute;left:0;right:0;top:0;display:flex;align-items:center;gap:12px;padding:calc(12px + env(safe-area-inset-top,0px)) 16px 32px;color:#fff;background:linear-gradient(rgba(0,0,0,.66),rgba(0,0,0,0));transition:opacity .25s;font:600 17px/1.35 var(--k-font,system-ui,'Segoe UI','Microsoft YaHei UI','PingFang SC',sans-serif)}" +
    ".k-theater__back{flex:none;width:44px;height:44px;border:0;border-radius:50%;background:rgba(0,0,0,.55);color:#fff;cursor:pointer;display:grid;place-items:center;padding:0}" +
    ".k-theater__back:focus-visible,.k-theater__next:focus-visible{outline:2px solid #fff;outline-offset:2px}" +
    ".k-theater__title{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;text-shadow:0 1px 3px rgba(0,0,0,.8)}" +
    ".k-theater__next{position:absolute;right:24px;bottom:96px;min-height:44px;padding:10px 18px;border:1px solid rgba(255,255,255,.7);border-radius:4px;background:rgba(0,0,0,.7);color:#fff;cursor:pointer;font:600 16px/1.3 var(--k-font,system-ui,'Segoe UI','Microsoft YaHei UI','PingFang SC',sans-serif)}" +
    ".k-theater__next[hidden]{display:none}" +
    ".k-theater--idle{cursor:none}.k-theater--idle .k-theater__top{opacity:0;pointer-events:none}" +
    "@media (prefers-reduced-motion:reduce){.k-theater__top{transition:none}}";
  K.theater = function (o) {
    if (theater) { if (o && o.items) for (var k in o.items) theater.items[k] = o.items[k]; return theater; }
    o = o || {};
    var items = o.items || {}, layer, video, top, title, next, idle = null, pageY = 0, nextId = null, inerted = [];
    function esc(s) { return window.CSS && CSS.escape ? CSS.escape(s) : String(s).replace(/["\\]/g, "\\$&"); }
    function item(id) {
      if (items[id]) return items[id];
      var b = document.querySelector('[data-k-play="' + esc(id) + '"]');
      if (!b) return null;
      return { src: b.getAttribute("data-src") || b.getAttribute("href"), poster: b.getAttribute("data-poster"),
               title: b.getAttribute("data-title") || b.getAttribute("aria-label") || "", next: b.getAttribute("data-next"),
               subtitles: b.getAttribute("data-subtitles"), lang: b.getAttribute("data-lang") };
    }
    function build() {
      if (layer) return;
      var st = document.createElement("style"); st.setAttribute("data-k-theater", ""); st.textContent = THEATER_CSS; document.head.appendChild(st);
      layer = document.createElement("div"); layer.className = "k-theater"; layer.hidden = true;
      layer.setAttribute("role", "dialog"); layer.setAttribute("aria-modal", "true"); layer.setAttribute("aria-label", o.label || "影片播放");
      layer.innerHTML = '<video playsinline controls preload="metadata"></video>' +
        '<div class="k-theater__top"><button class="k-theater__back" type="button" aria-label="' + (o.back || "返回") + '">' +
        '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg></button>' +
        '<div class="k-theater__title"></div></div><button class="k-theater__next" type="button" hidden></button>';
      document.body.appendChild(layer);
      video = layer.querySelector("video"); top = layer.querySelector(".k-theater__top");
      title = layer.querySelector(".k-theater__title"); next = layer.querySelector(".k-theater__next");
      layer.querySelector(".k-theater__back").addEventListener("click", function () { ctl.close(); });
      next.addEventListener("click", function () { if (nextId) ctl.open(nextId); });
      ["pointermove", "pointerdown", "keydown", "touchstart"].forEach(function (n) { layer.addEventListener(n, wake, { passive: true }); });
      // the page behind stays where it is: the layer swallows the wheel and the finger (no overflow change, so nothing reflows)
      ["wheel", "touchmove"].forEach(function (n) { layer.addEventListener(n, function (e) { e.preventDefault(); }, { passive: false }); });
      // Esc closes from anywhere in the player, also when focus sits on the browser's own film controls (they swallow the key)
      layer.addEventListener("keydown", function (e) {
        if (document.fullscreenElement || ctl.current == null) return;
        if (e.key === "Tab") {
          // Tab cycles the back arrow, the film and the next button only: inside the browser's own controls Chromium
          // keeps every key, so Esc would stop closing. Space and the arrows still work on the focused film.
          var stops = [layer.querySelector(".k-theater__back"), video].concat(next.hidden ? [] : [next]);
          var i = stops.indexOf(document.activeElement);
          e.preventDefault();
          try { stops[(i + (e.shiftKey ? -1 : 1) + stops.length) % stops.length].focus({ preventScroll: true }); } catch (err) {}
          wake();
          return;
        }
        if (e.key !== "Escape") return;
        e.preventDefault(); e.stopPropagation(); ctl.close();
      }, true);
      video.addEventListener("pause", wake); video.addEventListener("play", wake);
      // Chromium keeps keys inside its own film controls after a click on them: give focus back to the film itself,
      // so Esc still closes the player (reported by the china-city-films round-2 review)
      ["pause", "play", "volumechange", "seeked", "ratechange"].forEach(function (n) {
        video.addEventListener(n, function () { if (!layer.hidden && document.activeElement === video) { try { video.blur(); video.focus({ preventScroll: true }); } catch (e) {} } });
      });
      video.addEventListener("ended", function () {
        var it = nextId && item(nextId);
        if (it) { next.textContent = (o.nextLabel || "下一部：") + (it.title || ""); next.hidden = false; wake(); }
        else ctl.close();
      });
      ctl.el = layer; layer.setAttribute("data-k-detail", "player");   // K.detail reads ctl.el
    }
    function wake() {
      if (!layer) return;
      layer.classList.remove("k-theater--idle");
      clearTimeout(idle);
      idle = setTimeout(function () { if (video && !video.paused && next.hidden) layer.classList.add("k-theater--idle"); }, 3000);
    }
    var ctl = K.detail({
      kind: "player", prefix: o.prefix || "watch=", restore: false,
      show: function (id, info) {
        var it = item(id);
        if (!it || !it.src) return false;
        build();
        // turn the old subtitles off before removing them, or their cue stays painted under the next film's (places review)
        Array.prototype.forEach.call(video.textTracks || [], function (tt) { tt.mode = "disabled"; });
        while (video.firstChild) video.removeChild(video.firstChild);
        if (it.poster) video.poster = it.poster; else video.removeAttribute("poster");
        video.src = it.src;
        if (it.subtitles) {
          var tr = document.createElement("track"); tr.kind = "subtitles"; tr.src = it.subtitles; tr.srclang = it.lang || "zh"; tr.default = true;
          video.appendChild(tr);
        }
        title.textContent = it.title || ""; nextId = it.next || null; next.hidden = true;
        if (layer.hidden) {
          pageY = window.scrollY;
          // the page behind cannot take focus or clicks while the film is open (Tab stays in the player)
          inerted = [];
          Array.prototype.forEach.call(document.body.children, function (n) {
            if (n !== layer && !n.inert && !/^(SCRIPT|STYLE|LINK|TEMPLATE)$/.test(n.tagName)) { n.inert = true; inerted.push(n); }
          });
        }
        layer.hidden = false; layer.setAttribute("data-k-item-open", id);
        wake();
        if (!info.restored) { var p = video.play(); if (p && p.catch) p.catch(function () {}); }   // sound only from the viewer's own tap
        try { video.focus({ preventScroll: true }); } catch (e) {}   // Space and the arrows go to the film, not to a button
        if (o.onOpen) o.onOpen(id, it);
        return true;
      },
      hide: function (id) {
        if (!layer) return;
        clearTimeout(idle);
        try { video.pause(); video.removeAttribute("src"); video.load(); } catch (e) {}
        layer.hidden = true; layer.removeAttribute("data-k-item-open");
        inerted.forEach(function (n) { n.inert = false; }); inerted = [];
        if (window.scrollY !== pageY) window.scrollTo(0, pageY);
        if (o.onClose) o.onClose(id);
        // focus back on the film's own play control when nothing else took it (opened by a link, Forward, or a restored address)
        setTimeout(function () {
          var a = document.activeElement;
          if (a && a !== document.body && a !== document.documentElement && !layer.contains(a)) return;   // focus left inside the hidden player counts as lost
          var bs = document.querySelectorAll('[data-k-play="' + esc(id) + '"]'), i;
          for (i = 0; i < bs.length; i++) if (bs[i].getClientRects().length) { try { bs[i].focus({ preventScroll: true }); } catch (e) {} break; }
        }, 0);
      }
    });
    ctl.items = items;
    document.addEventListener("click", function (e) {
      var b = e.target.closest && e.target.closest("[data-k-play]");
      if (!b || e.defaultPrevented) return;
      e.preventDefault();
      ctl.open(b.getAttribute("data-k-play"), { from: b });
    });
    theater = ctl;
    setTimeout(ctl.restore, 0);
    return ctl;
  };

  function auto() { wrapKit(); if (!theater && document.querySelector("[data-k-play]")) K.theater(); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", auto); else setTimeout(auto, 0);

  /* ---------- the way back to the Website Library: a small Saturn before the site's name (1.4.0) ----------
     It goes inside the name at the top left, so it never lies on top of anything; where it does not fit in the header as
     it is, it is taken out again. Opened from the Library it uses the browser's own Back, which returns to the same card;
     otherwise it opens the Library (#back: at the card last opened in this tab, if there is one).
     Not on full-screen games, slides, votes, login pages and framed pages. A page can choose the place with
     data-k-home on the element that holds its name, or refuse with <meta name="library-mark" content="none">. */
  var LIB = "https://site-library.falconshire.com/", LIB_KEY = "kFromLibrary";
  var LIB_OFF = /^(site-library|meet|vote|tiles|claude|erp-one|kids-science-house|curiosity-galaxy|geneseeq)\./;   // the last three: a child's full-screen page, a drawn map to its very corner, a company's own site
  function libraryMark() {
    var mark = null, tries = 0, failed = false, nav = window.navigation;
    function meta(n) { var m = document.querySelector('meta[name="' + n + '"]'); return m ? m.content : ""; }
    if (LIB_OFF.test(location.hostname) || /^\/(vote|_falcon-auth)\//.test(location.pathname)) return;

    // the history entry this visit from the Library began with
    try {
      if (document.referrer.indexOf(LIB) === 0) {
        var t = performance.getEntriesByType("navigation")[0];
        if (!t || t.type === "navigate") sessionStorage.setItem(LIB_KEY, nav && nav.currentEntry ? nav.currentEntry.key : "n" + history.length);
      }
    } catch (e) {}
    function stepsBack() {
      try {
        var key = sessionStorage.getItem(LIB_KEY);
        if (!key) return 0;
        if (!nav || !nav.currentEntry) return key === "n" + history.length ? 1 : 0;
        var list = nav.entries();
        // the first entry of this site must be the one opened from the Library, with something before it (not a new tab)
        return list.length && list[0].key === key && history.length > list.length ? nav.currentEntry.index + 1 : 0;
      } catch (e) { return 0; }
    }
    function go(e) {
      if (e.type === "keydown" && e.key !== "Enter") return;
      if (e.button || e.metaKey || e.ctrlKey || e.shiftKey) return;
      e.preventDefault(); e.stopPropagation();
      var n = stepsBack();
      if (!n) { location.href = LIB + "#back"; return; }
      var t = setTimeout(function () { location.href = LIB + "#back"; }, 1500);
      window.addEventListener("pagehide", function () { clearTimeout(t); }, { once: true });
      history.go(-n);
    }

    function box(n) { return n.getBoundingClientRect(); }
    function seen(n) {
      var r = box(n), s = getComputedStyle(n);
      return r.width > 8 && r.height > 8 && s.visibility !== "hidden" && +s.opacity > .05;
    }
    // the site's name: something called a brand near the top left corner, else the leftmost words of the top bar, else a title there
    function near(n, low) {
      var b = n.closest("button");
      if (/^(IMG|SVG|PATH|INPUT|SELECT|OPTION)$/i.test(n.tagName) || b && (b !== n || !/brand|logo/i.test(n.className)) || n.closest("svg,dialog,[aria-hidden='true'],[hidden],footer") || !seen(n)) return -1;
      var r = box(n), top = r.top + (/fixed|sticky/.test(getComputedStyle(n.closest("header") || n).position) ? 0 : window.scrollY);
      return top > low || top < -4 || r.left > innerWidth * .4 || r.left < -2 ? -1 : top + r.left;
    }
    function first(sel, low, test) {
      var all = document.querySelectorAll(sel), best = null, at = 0;
      for (var j = 0; j < all.length && j < 200; j++) {
        if (test && !test(all[j])) continue;
        var d = near(all[j], low);
        if (d >= 0 && (!best || d < at - 4)) { best = all[j]; at = d; }
      }
      return best;
    }
    function words(n) {
      for (var c = n.firstChild; c; c = c.nextSibling) if (c.nodeType === 3 && c.nodeValue.trim()) return true;
      return false;
    }
    function findName() {
      var own = document.querySelector("[data-k-home]");
      if (own) return seen(own) ? own : null;
      var n = first(".k-brand", 90) || first("[class*='brand' i],[class*='logo' i],[class*='wordmark' i],[class*='mast-name' i],[class*='identity' i]", 90) ||
        first("header *,nav *,[class*='topbar' i] *", 60, words) || first("[class*='bar' i] > *", 60, words);
      if (n) {
        n = n.closest("a") || n;
        // a sign drawn beside the words belongs to the name
        for (var p = n.parentElement; p && !/^(HEADER|NAV|MAIN|BODY)$/.test(p.tagName) && box(p).width < Math.min(innerWidth * .6, 420) && box(p).height < 64 && p.querySelectorAll("a,button,input,select").length < 2; p = p.parentElement) n = p;
        return n;
      }
      n = first("h1", 60, words);
      return n && box(n).left < 60 ? n : null;
    }
    // no name at the top (a picture fills the screen): the corner itself, when nothing else is there
    function corner() {
      for (var x = 8; x <= 62; x += 9) for (var y = 8; y <= 62; y += 9) {
        var n = document.elementFromPoint(x, y);
        if (!n || n.closest("a,button,input,select,label,[role=button],[data-k-item],h1,h2,h3,p,nav") || words(n)) return false;
        var r = box(n);
        if (r.width < Math.min(innerWidth, 300) * .8 || r.height < 120) return false;
      }
      return true;
    }
    function measure(name) {
      var bar = name.closest("header,nav,[class*='topbar' i],[class*='masthead' i]") || name.parentElement;
      var r = box(name), end = document.elementFromPoint(Math.min(r.right, innerWidth) - 4, r.top + r.height / 2);
      var out = { left: r.left, open: !!end && (name.contains(end) || end.contains(name)), page: document.documentElement.scrollWidth, bar: box(bar).height, high: box(name).height, over: name.clientWidth && name.scrollWidth > name.clientWidth + 1, cut: 0, near: [] }, all = [name].concat([].slice.call(bar.querySelectorAll("*")));
      all.slice(0, 160).forEach(function (n) {
        if (n.closest(".k-home") || !n.childNodes.length) return;
        if (n.scrollWidth > n.clientWidth + 1 && n.clientWidth && getComputedStyle(n).overflowX !== "visible") out.cut += 1;
      });
      // whatever stands beside the name, to see that the wider name does not run into it
      for (var p = name; p && p !== bar.parentElement; p = p.parentElement) {
        var s = p.nextElementSibling;
        // (what is on another line cannot be run into)
        while (s && !(box(s).width && box(s).top < box(p).bottom - 2 && box(s).bottom > box(p).top + 2 && /^(static|relative)$/.test(getComputedStyle(s).position))) s = s.nextElementSibling;
        if (s) out.near.push(box(s).left - box(p).right, box(s).top, box(s).right > innerWidth + 1 ? 1 : 0);
      }
      return out;
    }
    function fits(name, was) {
      var now = measure(name), r = box(mark), hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
      if (now.page > was.page + 1 || now.bar > was.bar + 2 || now.high > was.high + 6 || now.cut > was.cut || now.over && !was.over) return false;
      if (r.left < 0 || r.top < 0 || r.width < 18 || !hit || !(hit === mark || mark.contains(hit))) return false;
      if (Math.abs(now.left - was.left) > 60 || was.open && !now.open) return false;   // pushed aside, or its end now under something else
      for (var i = 0; i < now.near.length; i += 3) {
        if (now.near[i] < Math.min(was.near[i], 0) - 1 || Math.abs(now.near[i + 1] - was.near[i + 1]) > 4 || now.near[i + 2] > was.near[i + 2]) return false;
      }
      return true;
    }
    function make(name, before) {
      var zh = /^zh/i.test(document.documentElement.lang || "") || /[\u4e00-\u9fff]/.test(document.title), text = zh ? "回到网站库" : "Back to the Website Library";
      mark = document.createElement(name.closest("a") && !before ? "span" : "a");   // no link inside a link
      if (mark.tagName === "A") mark.href = LIB; else { mark.setAttribute("role", "link"); mark.tabIndex = 0; mark.addEventListener("keydown", go); }
      mark.className = "k-home"; mark.title = text; mark.setAttribute("aria-label", text);
      mark.innerHTML = '<svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="24" fill="#0d2446"/><circle cx="24" cy="24" r="23.2" fill="none" stroke="#9fdcff" stroke-opacity=".45" stroke-width="1.6"/>' +
        '<g transform="rotate(-16 24 25)" fill="none" stroke="#bff4ff" stroke-width="2.6"><ellipse cx="24" cy="25" rx="17.5" ry="5.6"/></g><circle cx="24" cy="25" r="8.6" fill="#f1c16a"/>' +
        '<path d="M6.5 25a17.5 5.6 0 0 0 35 0" transform="rotate(-16 24 25)" fill="none" stroke="#bff4ff" stroke-width="2.6"/></svg>';
      mark.addEventListener("click", go);
    }
    function style() {
      if (document.getElementById("k-home-css")) return;
      var s = document.createElement("style"); s.id = "k-home-css";
      s.textContent = ".k-home{all:unset;pointer-events:auto;box-sizing:border-box;position:relative;display:inline-block!important;flex:none;width:26px;height:26px;margin:0 10px 0 0;vertical-align:middle;cursor:pointer;border-radius:50%;line-height:0;transition:transform .15s ease}" +
        ".k-home::after{content:'';position:absolute;inset:-9px}.k-home svg{display:block;width:100%;height:100%;max-width:none;margin:0}.k-home:hover{transform:scale(1.1)}" +
        ".k-home:focus-visible{outline:2px solid #2f9fd0;outline-offset:3px}.k-home[data-tight]{width:22px;height:22px;margin-right:7px}" +
        ".k-home[data-alone]{align-self:center;margin-left:8px}.k-home[data-aside]{position:absolute;margin:0;top:50%;transform:translateY(-50%)}" +
        ".k-home[data-corner]{position:absolute;z-index:50;left:16px;top:16px;width:30px;height:30px;margin:0;box-shadow:0 1px 6px rgba(0,0,0,.35)}@media print{.k-home{display:none!important}}";
      document.head.appendChild(s);
    }
    function atCorner() {
      if (++tries < 3 || findName() || window.scrollY > 4 || !corner()) { K.page.library = "no place"; return; }   // a header may still be on its way
      make(document.body);
      mark.setAttribute("data-corner", "");
      document.body.appendChild(mark);
      K.page.library = "corner";
    }
    function place() {
      if (failed) return;
      if (mark && mark.isConnected) {
        if (!mark.hasAttribute("data-corner")) return;
        mark.style.display = "none";   // a header that came late takes the corner back
        if (!findName() && (window.scrollY > 4 || corner())) { mark.style.display = ""; return; }
        mark.remove();
      }
      var name = findName();
      if (document.querySelector('header a[href*="site-library.falconshire.com"]')) return;
      style();
      if (!name) { atCorner(); return; }
      if (name.kHomeOld) { name.style.paddingLeft = name.kHomeOld[0]; name.style.marginLeft = name.kHomeOld[1]; name.style.position = name.kHomeOld[2]; }   // its words were drawn again
      var was = measure(name), css = getComputedStyle(name), left = parseFloat(css.paddingLeft) || 0;
      var old = name.kHomeOld = [name.style.paddingLeft, name.style.marginLeft, name.style.position], gap = parseFloat(css.marginLeft) || 0;
      make(name, alone);
      function undo() { mark.remove(); mark.style.left = ""; name.style.paddingLeft = old[0]; name.style.marginLeft = old[1]; name.style.position = old[2]; }
      // nothing to press inside a button, nor inside the first of a row of tabs: the mark stands before it
      var alone = name.tagName === "BUTTON" || name.tagName === "A" && (/tab/i.test(name.className) || !/home|name|title|brand|logo|mark|identity|seal/i.test(name.className)) && name.parentElement.querySelectorAll("a").length > 2;
      // a name in a frame, or with a bar drawn before it, is one sign: the mark stands outside it
      var whole = parseFloat(css.borderLeftWidth) > 0 || !/^(none|normal|)$/.test(getComputedStyle(name, "::before").content);
      // in the name; beside its two lines; before a name of fixed size. Each also smaller
      for (var i = 0; i < 6; i++) {
        var way = i >> 1, wide = i % 2 ? 29 : 36;
        mark.toggleAttribute("data-tight", i % 2 === 1); mark.toggleAttribute("data-aside", way > 0); mark.toggleAttribute("data-alone", alone);
        if (way && css.position === "static") name.style.position = "relative";
        if (alone && way) break;
        if (!alone && way < 2 && whole) continue;
        if (way === 1) { name.style.paddingLeft = left + wide + "px"; mark.style.left = left + "px"; }
        if (way === 2) { name.style.marginLeft = gap + wide + "px"; mark.style.left = -wide + "px"; }
        if (alone) name.parentNode.insertBefore(mark, name); else name.insertBefore(mark, name.firstChild);
        if (fits(name, was)) { K.page.library = "shown"; return; }
        undo();
      }
      mark = null;
      atCorner();
    }
    function run() { try { place(); } catch (e) { failed = true; if (mark) mark.remove(); K.page.library = String(e); } }
    function start() {
      if (/^(game|slides)$/.test(meta("page-type")) || meta("library-mark") === "none" || document.body.classList.contains("k-deck")) return;
      run();
      [500, 1500, 3500, 7000, 12000].forEach(function (ms) { setTimeout(run, ms); });
      // a page that draws its header again
      ["popstate", "hashchange", "click"].forEach(function (n) { window.addEventListener(n, function () { setTimeout(run, 400); }, { passive: true }); });
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
  }
  try { if (/\.falconshire\.com$/.test(location.hostname) && window.top === window) libraryMark(); } catch (e) {}

  /* ---------- "stayed over a minute" for 鹰眼's 访问量 page: only time with the page visible counts ----------
     Asks the login gateway (falconshire_auth.py, /_falcon-auth/stay) whether this opening is being counted, and tells it
     once when a minute is reached. No page address or name is sent, nothing is stored in the browser, errors are ignored.
     Only on falconshire.com, so local builds, mirrors and tests send nothing; not on meet, which has a login of its own
     and no such address (it would answer 404). */
  function countStay() {
    var id = "", seen = 0, since = 0, timer = 0, nav = performance.getEntriesByType && performance.getEntriesByType("navigation")[0];
    function post(data) {
      return fetch("/_falcon-auth/stay", { method: "POST", credentials: "same-origin", keepalive: true,
        headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
    }
    function sync() {
      clearTimeout(timer);
      if (since) { seen += performance.now() - since; since = 0; }
      if (!id || document.visibilityState !== "visible") return;
      since = performance.now();
      timer = setTimeout(function () {
        document.removeEventListener("visibilitychange", sync);
        post({ id: id }).catch(function () {});
      }, Math.max(0, 60000 - seen));
    }
    // p: the browser had prepared this page before it was opened (its request came earlier, marked as such)
    post({ w: navigator.webdriver ? 1 : 0, p: nav && nav.activationStart > 0 ? 1 : 0 }).then(function (r) { return r.status === 200 ? r.json() : null; }).then(function (d) {
      if (!d || !d.id) return;
      id = d.id;
      document.addEventListener("visibilitychange", sync);
      sync();
    }).catch(function () {});
  }
  try {
    if (/\.falconshire\.com$/.test(location.hostname) && !/^meet\./.test(location.hostname) && window.top === window && window.fetch) {
      if (document.prerendering) document.addEventListener("prerenderingchange", countStay, { once: true }); else countStay();
    }
  } catch (e) {}
})();
