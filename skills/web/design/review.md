# Review before delivery

For delivery take §§1–3 in order, at most two effective rounds. Outside the web substitute the medium's render and scaling checks for browser checks.

**Inspection only.** Use the relevant checks and existing evidence. Name the version, pages, browsers, views and states seen. A screenshot cannot establish a click, live match, gate result or unseen layout. No site edits, delivery logging or publishing.

Reuse only current evidence for the same build or release, inputs, settings and states. Changed or expired results are **stale**. Missing, skipped, inaccessible or unidentified results are **unknown**. Preserve failures. For verification fill gaps and recheck fixes across affected views and uses of shared components.

Keep qc-gates and marathon requirements. Where enabled, run qc before previews and publishing, including qc-site's `site.render` and vision verdict. Require `qc.py gate <project> --build <dir>` exit 0 for the release build. Permitted UNKNOWN remains unknown. See `publish.md` after release.

## 1. Measured checks (pass or fail)

Run both for every page. Add the relevant component checks below, including embedded maps and films. `scripts/` is beside this file.

```
python scripts/shoot.py <page.html | URL> [--look report|showcase|tool|dashboard] [--full] [--views desktop-light,iphone-light] [--log <site folder>]
python scripts/page_check.py <page.html | URL> [--login] [--type T] [--open CSS]
```

- By default `shoot.py` logs type and look from `page-type` and its default or `page-look` (`types.md`). A missing type can draw only a note here but fails `page_check.py`. Overrides cannot replace declarations.
- Default first screens, light and dark each, are 1440×900 desktop (system Chrome) and iPhone 18 Pro Max (WebKit, Safari's engine, 440×760 visible, 3×, touch). A single theme looks the same in both modes. `--full` shoots whole pages. Inspect `small-light` (375×667) separately. It is measured but omitted from the contact sheet and automated first-screen floor.
- `--out <dir>` holds each PNG and `contact.png` (Codex uses project `.tmp` per `references/codex.md`, default on E: is `E:\AI\Claude\temp\shoot\<name>-<time>\`). Delivery results append to `design-log.csv` in the site folder or beside the page (`--log` for URLs). For permitted diagnostic captures direct both output and log to scratch.
- Fix hard failures (exit 1) including horizontal overflow, missing viewport meta, page or console errors, broken images, SimSun or other fallback in rendered `fonts` (Chromium sampling only), and `floor.fails`. Report headlines stop at 28 Chinese characters or 14 English words. A chart, map, figure, key table or key number must cover ≥12% of the report view. A showcase needs a picture, scene or map (≥50%). A tool needs a working control. The script detects presence and area. Judge content and operation separately.
- Fix or justify each in one line: low contrast, phone tap targets under 36px (lone controls under 44px), inputs under 16px, `floor.restraint` (stamps, counters, disclaimers, tool names), `floor.warn` (too many text sizes), three or more font families and report `aiTells` (gradient text, tracked capitals, eyebrows, unjustified numbered labels, side stripes, emoji icons).
- `page_check.py` returns one JSON line with fixes. Treat `fails` as hard failures and fix or justify each `warns` entry in one line. `unfinished` (未核) lists checks that stopped halfway or could not measure: the page has not passed (`pass` is false, exit 3 when nothing failed). Clear the cause and rerun. If it cannot be cleared, check that part by hand and report it as 未核. Opening an item changes the address. Esc and browser Back close without leaving or moving the page. Outside clicks close floating cards and drawers per `types.md`. No sound before a tap. Give rows and markers that open an item `data-k-item="<id>"`, and detail surfaces `data-k-detail="card|panel|drawer|sheet"` (hosted `page.js` sets this).
- Even on exit 0 inspect JSON, failed requests, notes and skipped cases. Check gaps on the real content, including states opened after load.

### Maps, films and canvas

- **Map.** Mark hand-made maps with `data-k-map`. For type `map` check full coverage directly under the nav, a floating panel ≤400px wide, no overlapping DOM markers, a full-screen phone map and a detail sheet.
- **Any map.** Run `python scripts/wheel_check.py <page.html | URL> [--login] [--map CSS] [--panel CSS]`. In its JSON line `zoom`, `escape`, `panel` and `return` must all be ok (`maps.md`, Interaction). Failures are hard failures. Account for omissions (e.g. no scrolling or panel) and verify applicable cases the script missed.
- **Film.** Mark play controls with `data-k-play`. Check the sound of the file the page plays (`film.md`). For type `film` the picture fills the window after first play. Check for inline video narrower than the text column on any type (`film.md`).
- **Canvas.** `page_check.py` runs `scripts/board_check.py` including in publishing and marathon. Hard requirements include no page scroll, ≥12px with Chinese or ≥11px without at opening and every index stop, at most 90 pieces of text at overview, ≥4 pressable nodes per zone at desktop overview (all if fewer), and clicking a zone enters it. Judge warnings by eye (missing way-in label, zone behind preceding zone, fit below 0.25). Follow `canvas.md` §7 including `wheel_check.py --map "[data-k-board]"`. Use `board_check.py <page> --shots DIR` separately for screenshots of every stop.

### Protected pages

On `"gated": true` rerun with `--login` or shoot the local build and name that scope. For a page's own PIN use `--storage KEY=VALUE`.

## 2. What a script cannot see
- Look at screenshots in a subagent where permitted and bring back only the findings. In a role that cannot delegate, inspect them directly. This does not replace an independent verdict.
- **Open `contact.png` and confirm each view shows what its name says**: the real page, loaded, not a lock screen, a spinner or a blank frame. Then look at it as the reader would.
- **Click test, on every page that has a control** (maps, catalogs, tools, decision pages, Artifacts with buttons, charts whose marks open a card). A static report whose only controls are links, a TOC and tooltips: check that the TOC and anchors jump without breaking Back, and that tooltips open on tap; nothing more. Clickable chart marks: click three, one of them a few pixels off centre, and check that the card names the mark clicked and that the mark is highlighted. With Playwright at 1440×900 and 440×760: click three representative targets, one with a cold cache and two in quick succession. After each click `scrollY` is unchanged and something visible responds within 150 ms; screenshots at 50, 150 and 300 ms show no white frame; browser Back closes the panel or goes up a level and Forward works; at 200% zoom (720×450 at scale 2) controls are larger and not clipped. One line per result.
- **Checklist** (one line each, yes or the fix): nothing from the Restraint list; chart rules in `charts.md` met, sources present where required (`page-rules.md` Honesty); images sharp, one style, right subject (`images.md`); nothing told apart by colour alone; on a revision, no link, field or heading lost.

## 3. The verdict (anything published, shared or delivered as finished)
An independent model judges the look in plain words with the screenshots attached. Follow the current global reviewer order, eligibility, effort and fallback rules (in Codex see `references/codex.md`). Skip the builder and reviewers that cannot see screenshots. Where the global route uses the catalog helper, run `python <models>/reviewer.py --builder <the model that built the page> --need images --agent <claude|codex|antigravity>` (models next to the skills: ~/.claude/models, ~/.codex/models, ~/.gemini/config/models). It prints where each runs (this PC, AWS Singapore, another PC's subscription) with the command. When one reports a limit, rerun with `--skip <it>` and take the next eligible reviewer. Name the actual reviewer in the log.

Private drafts, quick answers in chat and runs where the brief rules out an outside reviewer: answer the same questions yourself and log the verdict as `self`. This is distinct from a required review that could not run. In a marathon the final gate owns the independent review.

Give the reviewer:
- the contact sheet, plus the desktop and iPhone views;
- for a showcase page, two pages from `shelf.md` of the nearest kind; for a report, the page's own chart at full size;
- the page's type, purpose, reader and look in two lines, and the type's row from the `types.md` table. Do not give it the script output before it answers.

Ask exactly this, and nothing about points:
1. For a showcase: of these three pages, which looks weakest and why? For a report: can you state the finding and its evidence from the first screen alone? For a canvas: from the overview alone, what does this system do, where does it start and end, and what are its parts?
2. Would the owner call this page 好看 for its purpose, or would they call it plain, empty, cluttered or ugly? Say which, and where.
3. The three worst things about how it looks, most important first, each with the fix.
4. One word: ship, fix or rebuild.

Then:
- **ship:** deliver. **fix:** make the named fixes, re-shoot only the affected views, and ask once more. **rebuild:** the direction is wrong; start the first screen again (for a showcase, from another of the three directions).
- After the second round, deliver with what is still open stated plainly. Do not ask a third time. The verdict and round limit never override a blocking check or release permission.
- Record it: `python scripts/shoot.py <page> --look <look> --verdict "<reviewer>: <ship|fix|rebuild>; worst: <one phrase>"`.
- Tell me the result in one line of plain words, with no scores: who reviewed, the verdict, and the worst remaining weakness.
