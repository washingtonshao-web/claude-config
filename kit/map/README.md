# Kit map assets

Shared basemap and China boundary layers for every Falconshire map (rules: design skill `maps.md`).

- `tiles/relief/{z}/{x}/{y}.webp`: 512 px shaded-relief raster tiles in Natural Earth style, Web Mercator XYZ. World z0–4; z5 covers China only (x 22–28, y 10–14). Taken from the 杯中山河 site (`claude-drinks`, release 2026-09-30), the look Yang approved.
- `geo/*.json`: GeoJSON lines and label points (lng/lat). `cn_prov_lines` / `cn_pref_lines` are province and prefecture boundaries; `cn_*_labels` carry `n` (short name), `full` and `ad` (admin code). Also `cn_outline`, `borders` (country borders), `country_labels`, `physical_labels` (seas, ranges, deserts).
- Higher zoom (added 2026-11-23): China relief z6–10 lives only on the tiles host, `https://tiles.falconshire.com/v1/relief/{z}/{x}/{y}.webp` (public, CORS open, 30-day cache; the host also serves z0–5, so one URL covers every level). z7–10 are 256 px native tiles from the leaders map's AWS Terrain Tiles render; z6 joins 46 complete 2×2 groups of z7 into 512 px tiles and fills the rest of the China footprint with 94 256 px crops of z5. Coverage above z4 is sparse, not a world z10 pyramid: `relief-coverage.json` lists every tile and its pixel size per level. The 17,069 tiles (162 MB) stay off the kit so `apply_kit.py` does not copy them into every page.
- Relief viewer past z5: use the tiles-host URL, set `maxNativeZoom` from the coverage for the region in view (up to 10 inside covered China) and the tile size per level (z6 mixed, z7–10 256 px). Never request tiles the coverage does not list and never stretch relief more than one level; past the coverage, switch to `K.basemap` below. A page that hard-codes `maxNativeZoom: 4` or `5` keeps its old detail until that setting changes. To render more, `D:\Claude\260909\tools\relief-hi.py` (AWS Terrain Tiles).

`apply_kit.py` copies this folder to `<page dir>/kit/map/` when a page references `kit/map/`.

## Vector basemap (`basemap.js`)

Self-hosted street-level basemap (Protomaps/OSM vector tiles, Asia z0–14, world z0–7) on `https://tiles.falconshire.com`. Chinese labels, kit borders (`borders.json`, South China Sea dashes, `cn_prov_lines` up to z8), Taiwan labelled 台湾; OSM country and disputed lines are never drawn. Light and dark styles.

```html
<div id="map" style="height:70svh"></div>
<script src="kit/map/basemap.js"></script>
<script>
  K.basemap("#map", { center: [118.79, 32.05], zoom: 11 }).then(function (map) {
    // style is loaded: add your sources and layers here
  });
</script>
```

Options: `center` [lng, lat], `zoom`, `bounds` [[w, s], [e, n]] (overrides center/zoom), `dark` (`true`/`false`, default follows the kit theme), `interactive` (default true), `controls` (false hides +/−), `maxZoom` (default 16), `options` (extra MapLibre map options), `early` (resolve at `style.load` instead of `load`, so your data layers draw before the base tiles finish). On touch screens one finger scrolls the page (cooperative gestures). The map element gets `isolation: isolate`, so MapLibre's panes stay below the kit drawer, and its +/− buttons are 44 px on every pointer. Loads MapLibre GL 5.24.0 and PMTiles 4.4.1 from the tiles host once per page; failed range requests are retried once. Attribution (© OpenStreetMap contributors · Protomaps) stays visible in compact form.

Styles: default `light.json` is the colourful AMap-like street map (2026-10-17); `quiet: true` loads the pale `quiet.json` for data maps (choropleths, atlases) where the basemap should stay in the background; `dark: true` wins over `quiet`.

## Wheel behaviour (`wheel.js`, added 2026-12-11)

One desktop wheel behaviour for every map (rules: design skill `maps.md`, Interaction): the wheel zooms at once with no click and no Ctrl, and the page is never trapped. Touch is left to each map.

- `K.basemap` loads it and applies it: `K.basemap(el, { wheel: { panels: "#list" } })`; `wheel: false` opts out.
- Leaflet: `<script src="https://tiles.falconshire.com/kit/wheel.js"></script>` before the page script, then `if (window.K && K.mapWheel) K.mapWheel(map, { panels: "#list" });`. Leave Leaflet's `scrollWheelZoom` at its default (on).
- Hand-made SVG or canvas map: `var g = K.mapWheel.gate(el, { atMin: function () { return zoom <= minZoom; } });` then, first in the wheel handler, `if (!g.mine(e)) return;` before any `preventDefault`. `K.mapWheel.down(el)` adds the ↓ button, `K.mapWheel.panels(list)` frees the side panels.
- Options: `panels` (selector or elements), `minZoom` (treat this zoom as the widest view), `out` (levels wider than the page's own widest view that the wheel may go before it scrolls the page; default 3), `rate: false` (keep the map's own wheel speed; MapLibre is otherwise set to about half a level per notch), `down: false` or `{bottom: px}`, `bar: false` (leave the page scrollbar alone; it is otherwise made 24 px wide), `top` (px under a sticky header; found automatically).
- Rebuilt maps and extras (1.4): `K.mapWheel` returns `{mine(e), dispose()}`. Removing the map (`map.remove()`) disposes it, and a new map in the same container replaces the old one, so single-page apps need no cleanup. A scrolling list drawn inside the map scrolls itself; the map does not zoom under it. Known limits: Firefox keeps its own scrollbar width (it has no setting for a wider bar); on a touch laptop a MapLibre map that used cooperative gestures moves with one finger, because MapLibre has one switch for wheel and touch.
- One hosted copy: pages load `https://tiles.falconshire.com/kit/wheel.js` (one-hour cache), never a copy of their own, so a fix reaches every site. Deploy after a change: `scp wheel.js aws-static-admin:/tmp/kit-wheel.js`, then `sudo install -o root -g root -m 0644 -D /tmp/kit-wheel.js /srv/tiles/kit/wheel.js`. Check any page with the design skill's `scripts/wheel_check.py` before and after, and after every deploy run it on live pages of each kind (MapLibre with `maxBounds`, Leaflet, a hand-made map): a change that passes local fixtures can still break a live map, and the one copy breaks them all at once.

To keep place names above your data, insert data layers below the place labels: `map.addLayer(layer, "places_subplace")`. `base` (testing only) serves style, fonts, sprites, geo and libraries from another origin while the tile archives stay on the tiles host.
