# Page rules

## Report look (house style decided 2026-10-03, fonts revised 2026-10-14)
| Question | Decision |
|---|---|
| Signature color | Falcon copper `#b4531f` for the top rule, chart tabs, rubric and section numbers (where a page has them); never for data. Red stays for negatives and risk |
| Fonts | One system sans everywhere: Segoe UI / -apple-system for Latin, Microsoft YaHei UI / PingFang SC for Chinese. Headlines bold 700 (never 900: Latin Black next to CJK Bold looks uneven). Georgia serif only on English pages. No Chinese serif and no web fonts: Windows has no CJK serif, so the stack falls to SimSun |
| Density | Medium: prose alternates with charts. Desktop uses the width (side TOC, two-up charts); phone is one column |
| Annotation | Every chart: a conclusion title plus 1–2 short notes with leader lines on the points that matter. Apply the sorted-ranking and map exceptions in `charts.md` |
| Interaction | As interactive as the content allows (decided 2026-12-05). On a web page, a mark that stands for one person, company, place or item (a chart dot or bar, a map region, a table row) opens its detail on click or tap: a card beside the mark or a panel under the chart, with the chosen mark highlighted and a sensible one already open, because I want to open whatever I am looking at. The same holds for names in text: a name in a list, a chip, a "+14" or a sentence opens that item's card (a floating card or side panel with its numbers and a small chart with a labelled scale), not just a scroll to a table; build one card per kind of item and open it from everywhere it is named (2026-12-08). Hover tooltips are an extra, never the only way in. Atlases also get filters and switches; motion only when it explains something |
| Office files | Slides and Word use the same system (white page, copper rule, same palette, conclusion titles) |

## First screen

Restraint must never leave a screen of words. Check the opening on desktop and phone with `shoot.py --look report|showcase|tool|dashboard` and by eye.

- A report opens with a headline of about 24 Chinese characters or 12 English words (the check fails above 28 or 14), the verdict and a visual. Use a chart, map, figure, small table of key numbers or one key number. Measure, unit, period and detail go in the line under the headline.
- Above the first visual on a phone put the headline, one line of lede and the verdict. Move date and data cutoff below the verdict or to sources, on one line. If the visual still does not start on the first screen, shorten what sits above it.
- A dashboard opens on its numbers (`dashboard.md`).
- A showcase opens with one full scene, its title and one way in (`showcase.md`). A tool opens on the working control with a real result. Both follow the type's skeleton in `types.md`. A data atlas opens with the map and the finding in the panel or chip (`maps.md`).

## Type and colour

- **Conclusion first** (report look). Page headlines, slide titles and chart titles state the finding ("德国仍居首"), not the topic ("各国出口额"). The subtitle carries measure, unit and period.
- **One accent color** for emphasis in data (`--k-accent`, editorial blue `#006ba2`); everything else in muted tones. The categorical series palette (`charts.md`) is only for charts whose categories each need their own identity. Red, amber and green are reserved for status (risk, assumption, good).
- **Colour is never the only signal.** I am colour-blind. Anything told apart by colour is also told apart by a label, a shape, a pattern or its position: status gets a word or icon, chart series get direct labels or different marks. Keep the house palette; do not swap in a "colour-blind palette".
- **Fonts.** Report look: the kit stack, nothing else, including canvas and SVG text; Office files use Microsoft YaHei UI. Showcase look: one display typeface as `showcase.md` allows. Text sizes come from the kit's scale (`--k-fs-*`), not one-off values. `shoot.py` reports the fonts actually rendered; SimSun is a hard failure under either look.

## Phones and legibility

- **Phones.** Benchmark on iPhone 18 Pro Max in Safari (440 pt wide, ~760 pt visible first screen). It must still work at 375. Use `<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">`, 16px side gutters and no horizontal page scroll. Wide tables scroll in their own box or stack. Use `dvh`/`svh` instead of `vh` for full-screen blocks. Pad fixed bars with `env(safe-area-inset-*)`.
- **Touch.** Allow 44px for a lone control and 36px for controls packed in a row (toolbars, filter chips, segmented switches) so filters leave the first screen clear. Inline links are exempt. Never pad one to 44px and break the line. Enlarge its hit area with an invisible `::after` only where taps miss. Inputs at least 16px. Nothing works only on hover.
- **Contrast.** Text at least 4.5:1 against its background, measured on the image when text sits on a picture; chart marks at least 3:1.
- **Chinese typography.** Space between Chinese and Latin text or numbers ("出口 1,726 亿美元"); full-width punctuation in Chinese sentences; thousands separators; dates as 2026年6月 or 2026-06; units in the subtitle or right after the number. No uppercase or wide letter-spacing on Chinese.

## Interaction feel

- A click responds within 150 ms without a page jump or a white flash between states. Panels have Back as well as Close. No dark overlay behind side panels.
- Show which mark owns the open detail (2026-12-15). Immediately give the clicked bar, dot, region or row a dark outline or marker and dim the others. Colour alone is insufficient. Keep it selected until cleared by clicking it again, Close or Esc.
- A floating card or drawer closes on an outside click. The address names the open item. Follow the surface rules in `types.md`, including the exceptions for sheets, panels, typing and playback.
- Over a map the wheel zooms at once, with no click and no Ctrl, and the page is never trapped (`maps.md`).

## Honesty

Under the report look every figure and table keeps one short source line of its own, also after a words pass (`writing.md`, de-ai). Full references, links and method go in one place (drawer, footnote or method page). A showcase page needs none. Drop source lines or keep the sources in one drawer or footer if they are worth having (owner, 2026-12-18). Label illustrative data 示例 under either look.

## Kit

The kit at `E:\Claude\sites\_kit` (`v1.css`, `v1.js`, `styles/editorial.css`, `map/`, `deck/`, `apply_kit.py`) is the single source of colors, type, spacing and map assets. Start from `kit-reference.md`, which lists the components and the kit behaviour that surprises people; open `v1.css` only to debug one rule, and never copy it into a page. In Python get colors from `python scripts/tokens.py --style editorial` instead of typing hex values.

## When the looks were decided

- 2026-10-03: the report house style, with `editorial` as the default for data.
- 2026-10-14: its fonts revised to one system sans.
- 2026-11-17: the look follows the purpose, report or showcase.
