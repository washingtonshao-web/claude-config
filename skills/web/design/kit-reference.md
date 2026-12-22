# Falconshire kit v1 — component reference

All classes are prefixed `k-`. Tokens are CSS variables `--k-*`; use them in page CSS instead of raw hex. Start here; open `v1.css` only to debug one specific rule, and never copy it into a page.

## Behaviour that surprises people (read before building)
| Width or thing | What the kit does | What to do |
|---|---|---|
| Under 600px | Drawer becomes a bottom sheet (`max-height: 88vh`); `.k-map__hint` is hidden; `.k-table` gets `min-width: 620px` and scrolls | Phone hint: one line under the map instead. Tables with many columns: stack each row into a block on phones rather than scroll |
| Under 720px | `.k-nav` and `.k-toc` are hidden; gutter 16px, body 16px (17px from 720px) | A page with 4+ sections adds a compact jump row (chips or a `<select>`) under the header on phones |
| 900px and up (JS) | The drawer is a non-modal side panel, 480px wide, fixed at the right, z-index 100 | If the page already has a list on the right, open details inside that list's own panel instead (`maps.md`) |
| `.k-hero h1` | `--k-fs-4xl`, 32–60px; the editorial skin sets `--k-fs-3xl` | Report pages on another skin set `--k-fs-3xl` so the verdict and the chart fit the first screen. Showcase titles may go larger (`showcase.md`) |
| `:where(.k) :where(img, svg, video)` | `max-width: 100%; height: auto; display: block` | Inline SVG charts: give the SVG a `viewBox` and let it scale; set an explicit `width` only when you mean it |
| `.k-btn` | Sets `display: inline-flex`, `min-height: 40px`; `.k-btn--icon` is 40×40; both 44px under 720px | Hide with `hidden` plus `.k-btn[hidden] { display: none }` |
| `.k-map__controls button` | 44×44, colours hard-coded for dark maps; `.k-map__zoom` has its own dark backing | On a themed showcase map restyle them from the page tokens |
| Leaflet or MapLibre inside `.k-map` | `.k-map` sets `isolation: isolate`, so their panes (z-index up to 1000) stay below the kit drawer; kit controls, legend and hint sit at 1001 | A map container that is not `.k-map` needs `isolation: isolate` itself |
| `.k-tag--good`, `--warn`, `--bad` | Text uses `--k-good-ink` / `--k-warn-ink` / `--k-bad-ink`, at least 5.6:1 on the soft tints | Use the `-ink` tokens for any text on a status tint; keep `--k-good` etc. for marks and charts |
| `.k-callout` | A 4px accent stripe on the left | Fine to use; `shoot.py` does not count kit callouts as an AI tell |
| Theme toggle | `v1.js` draws a line-SVG sun or moon in every `data-k-theme-toggle` button | Keep `☾&#xFE0E;` in the markup as the no-JS fallback |
| Dark mode | Tokens are redefined under `@media (prefers-color-scheme: dark) :root:where(:not([data-theme="light"]))` and `:root[data-theme="dark"]` | A single-theme page (editorial light, or a dark showcase) sets its tokens on `:root` and again under both dark selectors, or the kit's dark values win in dark mode |
| `apply_kit.py` | Inlines `v1.css`, `v1.js`, skins and deck files | Run it on anything that leaves the build folder: published, sent as a file, or opened from another folder |

Token values: type `--k-fs-xs 12 · sm 14 · md 16/17 · lg 18 · xl 21 · 2xl 26 · 3xl clamp(28px, 4.2vw, 40px) · 4xl clamp(32px, 6vw, 60px)`; space `--k-sp-1…8` = 4 8 12 16 24 32 48 72; radius `--k-r-sm md lg`.

## Tokens
- Color: `--k-page --k-surface --k-surface-2 --k-ink --k-ink-2 --k-muted --k-line --k-line-strong --k-accent --k-accent-soft --k-good(-soft) --k-warn(-soft) --k-bad(-soft)`
- Chart: `--k-s1…--k-s8` (fixed order), `--k-seq-1…--k-seq-5`, `--k-grid --k-axis`
- Type: `--k-font --k-serif --k-mono`, sizes `--k-fs-xs sm md lg xl 2xl 3xl 4xl`
- Space `--k-sp-1…8` (4 8 12 16 24 32 48 72), radius `--k-r-sm md lg`, `--k-max` 1180px, `--k-measure` 40em
- Dark mode is automatic (OS) plus a toggle: any button with `data-k-theme-toggle`.
- Style skins: `<link rel="stylesheet" href="kit/styles/editorial.css">` after `v1.css` restyles the same components (house default for data work, see `charts.md`); `apply_kit.py` inlines it too. It adds `--k-brand` (falcon copper rule) and `--k-chart-font`, and is light-only. Fonts are system faces only (bold sans headlines; Georgia only under `lang="en"`).
- Map assets: `kit/map/tiles/relief/{z}/{x}/{y}.webp` (z0–5) and `kit/map/geo/*.json` (see `maps.md`); `apply_kit.py` copies them next to the page. China relief z6–10 stays on `https://tiles.falconshire.com/v1/relief/`, listed in `kit/map/relief-coverage.json`. Zoomable street/city maps: `kit/map/basemap.js` (`K.basemap(el, opts)` → Promise of a MapLibre map on the self-hosted vector basemap; see `kit/map/README.md`). Wheel behaviour for every map: `kit/map/wheel.js` (`K.mapWheel`, rules in `maps.md`); pages load the hosted copy `https://tiles.falconshire.com/kit/wheel.js`, and `K.basemap` loads it by itself.

## Skeleton
```html
<body class="k">
<header class="k-header"><div class="k-page k-header__in">
  <a class="k-brand" href="#top"><span class="k-brand__mark">杯</span><span class="k-brand__name">站名</span></a>
  <nav class="k-nav"><a href="#s1">章节</a></nav>
  <button class="k-btn k-btn--icon" data-k-theme-toggle type="button" aria-label="切换深浅色">☾&#xFE0E;</button>
</div></header>
<main id="top">
  <section class="k-hero [k-hero--image]" [style="background-image:url(hero.webp)"]><div class="k-page">
    [<div class="k-hero__eyebrow">系列名或报告类型</div>]<h1>标题</h1>
    <p class="k-hero__lede">一句话导语</p><div class="k-hero__meta"><span>…</span></div>
  </div></section>
  <div class="k-page k-with-toc">
    <nav class="k-toc"><a href="#s1">[01 ]…</a></nav>
    <div>
      <section class="k-section" id="s1">
        <div class="k-section__head">[<span class="k-section__num">01</span>]<h2>…</h2></div>
        <div class="k-prose"><p>…<span class="k-cite">[1]</span></p></div>
      </section>
    </div>
  </div>
</main>
<footer class="k-footer"><div class="k-page">…</div></footer>
```
Without a TOC, drop `k-with-toc`/`k-toc` and put sections directly in `.k-page`.
- Eyebrow (`k-hero__eyebrow`): only when it says something the h1 and meta line don't (series name, report type). Never the date; the date lives in `k-hero__meta`. Otherwise omit it. The kit sets no caps or tracking on it for Chinese; Latin caps at .06em only under `lang="en"`.
- Section numbers (`k-section__num` and "01 …" in the TOC): only when the report has 4+ sections and a TOC or in-text cross references ("见第 3 节"). Otherwise omit the number span; `k-section__head` with just the `h2` needs no extra CSS.

## Report blocks
- Verdict: `<div class="k-verdict"><div class="k-verdict__label">结论</div><p class="k-verdict__text">…</p><p class="k-verdict__note">…</p></div>`
- KPIs: `<div class="k-kpis"><div class="k-kpi"><div class="k-kpi__value">86<span class="k-kpi__unit">%</span></div><div class="k-kpi__label">…</div><div class="k-kpi__delta k-kpi__delta--up">▲ …</div></div></div>` (`--down` for red)
- Callout: `<div class="k-callout [k-callout--good|--warn|--bad]"><div class="k-callout__title">假设</div><div>…</div></div>`
- Figure: `<figure class="k-figure"><div class="k-figure__title">…</div><div class="k-figure__sub">单位…</div><div class="k-chart">SVG + <div class="k-tooltip"></div></div><figcaption>来源…</figcaption></figure>`
  SVG helper classes: `k-grid-line k-axis-line k-tick k-dlabel`; legend `<div class="k-legend"><span><i style="background:var(--k-s1)"></i>系列</span></div>`; tooltip shows with `data-show="true"`.
- Table: `<div class="k-table-wrap"><table class="k-table">…</table></div>`; numeric cells `class="k-num"`; highlight row `class="k-row--hi"`.
- Sources: `<ol class="k-sources"><li>作者/机构，标题，年份，<a>链接</a></li></ol>`

## Catalog blocks
- Search (sticky under header): `<div class="k-search"><input type="search" placeholder="…"></div>`
- Chips: `<div class="k-chips" [data-k-single]><button class="k-chip" aria-pressed="true">全部</button>…</div>`; each click fires a bubbling `k:chip` event.
- Cards: `<div class="k-grid k-grid--rows">` (use `k-grid--2` for two wide columns) containing `<button class="k-card" data-k-open="drawerId"><div class="k-card__media" style="background-image:url(…)"></div><div class="k-card__body"><div class="k-card__title">…</div><div class="k-card__meta">…</div><p class="k-card__text">…</p><div class="k-tags">…</div></div></button>` (`<a class="k-card">` for links).
- Tags: `k-tag` + `--accent --good --warn --bad`.
- Drawer (one scrim per page):
```html
<div class="k-scrim"></div>
<aside class="k-drawer" id="d1" aria-hidden="true">
  <button class="k-btn k-btn--icon k-drawer__close" data-k-close>✕</button>
  <div class="k-drawer__media" style="background-image:url(…)"></div>
  <div class="k-drawer__body"><h3 class="k-drawer__title">…</h3>
    <dl class="k-facts"><div class="k-fact"><dt>产区</dt><dd>…</dd></div></dl>
    <div class="k-prose">…</div><ol class="k-sources">…</ol></div>
</aside>
```
  JS: `kit.openDrawer(id)` / `kit.closeDrawers()` to fill one drawer dynamically. Behaviour: each open adds a history entry, so browser Back, ✕ and Esc close it; opening never scrolls the page. On screens ≥900px it is a non-modal side panel (no scrim, page stays scrollable, clicking another card swaps the drawer); on phones it is a bottom sheet with a clear scrim (`k-scrim--dim` opts into dimming; don't, unless asked).
- Tabs: `<div class="k-tabs"><button class="k-tab" aria-selected="true" aria-controls="p1">…</button></div><div class="k-tabpanel" id="p1">…</div>` (others `hidden`).
- Buttons: `k-btn`, `k-btn--primary`, `k-btn--icon`.

## Page behaviours (hosted `page.js` 1.4.0)
One hosted copy, `<script src="https://tiles.falconshire.com/kit/page.js"></script>` before the page script, never a copy in the site: a fix then reaches every site. Rules: `types.md` "Defaults for every type". A page that loads it and calls nothing is unchanged, except that a kit drawer closes on a click outside it and any `[data-k-play]` opens the player. On falconshire.com it also tells the login service when the page has been visible for a minute (1.3.0; the "stayed over a minute" column on 鹰眼 › 访问量; no address or name is sent), so a protected site without `page.js` has no such number.

- **`K.detail({el, kind, show, hide})`** – one contract for anything that opens an item. `kind`: `card` (floats beside its mark), `panel` (click empty map to return to the list), `drawer`, `sheet` (phone), `player`; it may be a function when one element is a panel on desktop and a sheet on phones. `show(id, {restored})` fills and shows the surface and returns `false` for an id that is not an item (a section anchor); `hide()` hides it. Returns `{open(id, {from}), close(), current, restore()}`. It writes `#id` to the address (one history entry per open, replaced on a switch), closes on Esc and browser Back, reopens on Forward and from a link, applies the click-outside rule for the kind, never moves the page, and returns focus to `from`. Closing preserves scroll unless following an anchor, and a link clicked outside an open card closes it and opens on that first click. `collapse` is what a sheet does on a tap outside; `prefix` (`"watch="`) lets two kinds of item share a page; `outside: "close"|"collapse"|"none"` overrides the kind; `url: false` keeps the address out of it. Call `restore()` once the data is loaded if a link may name an item.
  ```js
  var card = K.detail({ el: "#card", kind: "card",
    show: function (id) { var d = BY[id]; if (!d) return false; fill(d); cardEl.hidden = false; },
    hide: function () { cardEl.hidden = true; } });
  document.addEventListener("click", function (e) { var t = e.target.closest("[data-k-item]"); if (t) card.open(t.getAttribute("data-k-item"), { from: t }); });
  ```
  Mark every row and marker that opens an item with `data-k-item="<id>"`: the click handler above, the list-and-marker highlight and `page_check.py` all find them by it.
- **`K.view(map)`** – a Leaflet or MapLibre map's view in the address (`#id@zoom/lat/lng`), written after the visitor moves the map and restored from a link. `.restored` says whether a link set the view, so the page skips its own opening fit. A move counts as the visitor's once they press inside the map, its `.k-map` / `[data-k-map]` wrapper, `.k-map__controls`, anything marked `[data-k-view-touch]` or the `controls` option (elements or a selector), so +/−/复位 buttons outside the map box also write the view; `.touch()` marks it by hand.
- **`K.sheet(el, {handle, body})`** – phone bottom sheet with three rests, `peek` / `half` / `full` (`{peek, half: .5, full: .92}`). A tap on the grab bar steps peek → half → full → peek (1.1.3: the bar holds its own taps in WebKit/iOS Safari, which otherwise moves a tap near the sheet's top edge onto the map; the click after a step stops at the bar); a drag settles on the nearest rest (a flick goes one on); buttons and fields inside the handle are left to themselves, except a button as wide as most of the bar (or marked `data-k-sheet-grab`), which is the grab bar. A tap or a pan on the map drops it to the peek, unless the tap opened or switched an item (`map: el|selector` names the map when it is not MapLibre or Leaflet; `outside: false` turns this off). `peek` is px, or an element or selector whose bottom ends the peek (also `[data-k-sheet-peek]`); left out, the peek shows the whole handle when the handle is at least 56 px tall, else 112 px. Half is at least `halfRows` (3) rows (`[data-k-item]`, or `row: selector`) under whatever is pinned above and below the body, up to 75% of the screen, so a tall head raises half instead of hiding the list; the body's max-height leaves out the head and any footer, so the last row scrolls into view (left out, `body` is `[data-k-sheet-body]` or the scrolling box in the sheet that holds the most visible rows; with none, half stays at its share). `.to(rest)`, `.rest`, `.px(rest)` (the px in view, for map padding: use it instead of recomputing 50%); fires `k:sheet`; sets `data-k-rest` and marks the handle `data-k-sheet-handle`. It acts only under 720 px (`media` changes that) and leaves the element alone on desktop.
- **A link straight to an item** (`#kyoto`, `#watch=id`, opened fresh): the kit puts the page itself under it in the history, so browser Back closes the item and stays on the site (1.1.2).
- **`K.theater()`** – the full-window film player (`film.md`). Any `<button data-k-play="id" data-src="film.mp4" data-poster="frame.webp" data-title="片名" [data-next="id2"] [data-subtitles="zh.vtt"]>` opens it; the address becomes `#watch=id`; Esc, the back arrow and browser Back return to the page where it was. `K.theater({items: {id: {src, poster, title, next}}})` registers films that have no button. While it is open the page behind is `inert` (Tab stays in the player); on close focus returns to the film's play control (1.1.2).

- **The way back to the Website Library (1.4.0)**: every page that loads `page.js` on falconshire.com gets a small Saturn before the site's name, top left. It goes inside the name, never on top of anything, and is taken out again when the header has no room for it (`K.page.library` says `shown`, `corner`, `no place`). Opened from the Library it uses the browser's Back, so the Library returns to the same card. Not on `game` and `slides` pages, votes, login pages, frames and the hosts in `LIB_OFF`. Put `data-k-home` on the element holding the site's name to choose the place; `<meta name="library-mark" content="none">` refuses it. Do not build another home link into a site.

Test a change before deploying it: `python scripts/page_check.py <page> --page-js <local page.js>`, and the behaviour test beside the kit, `python E:\Claude\sites\_kit\tests\test_page_js.py`. Deploy: `scp page.js aws-static-admin:/tmp/kit-page.js`, then `sudo install -o root -g root -m 0644 -D /tmp/kit-page.js /srv/tiles/kit/page.js`; after keeping the live copy beside it as `page-<version>.js` (going back is copying that file over `page.js`; browsers hold the file for up to an hour); then run `page_check.py` on one live page of each kind, because the one copy can break them all at once.

## Starters
`E:\Claude\sites\_kit\starters\<type>.html` (`map`, `film`, `report`, `tool`, `catalog`): the type's skeleton with its contract already wired and passing `page_check.py`. Copy one into the site folder, replace the sample data and the parts not marked KEEP, give it the site's look, run `apply_kit.py`. Story, hub and game pages have no starter: their first screen is drawn from the subject (`showcase.md`); slides start from the deck kit below.

## Map chrome
`<div class="k-map">` + `.k-map__hint` (one-line pan/zoom hint), `.k-map__controls` (+ / − / ⟲ buttons and `.k-map__zoom` level text), `.k-map__legend`. Works around Leaflet/MapLibre containers or an SVG.

## Slide deck
`kit/deck/deck.css` + `kit/deck/deck.js` (after `v1.css` and `editorial.css`; `apply_kit.py` inlines them): `<body class="k k-deck">` with one `<section class="k-slide [k-slide--cover|--statement|--number|--chart|--quote|--section|--sources]">` per slide, 1920×1080 canvas, sizes `calc(N * var(--u))`. Parts: `k-slide__title __sub __lede __statement __figure __source __meta __body __sources __part`, `k-bigs`/`k-big`, `k-cols`, `k-notes`. `kit/deck/deck_pdf.py deck.html [--png all]` prints the 16:9 PDF. Layouts and checks: `slides.md` "HTML deck".

## Utilities
`k-muted k-ink2 k-small k-center k-num k-sr-only k-reveal k-stack k-grid`
