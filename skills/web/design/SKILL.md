---
name: design
description: Design rules before building, restyling or visually reviewing websites, maps, local HTML pages, Artifacts, slides, Word/PDF/HTML documents, charts and images.
---

# Design

For Geneseeq imagery, check geneseeq-kb `media` first. In Codex also read [references/codex.md](references/codex.md).

## How to use this skill

For every page (including local HTML and Artifacts), say **type and look** in your first line of work. Read its row, additions and common defaults in [types.md](types.md). Type sets the skeleton and behaviour, purpose sets the look. Check existing declarations against the page.

- **Inspect only.** Match the supplied evidence to the question and relevant part of `review.md`. Changed inputs or expiry make results stale. Missing evidence leaves a check unknown. State coverage and flag any inferred type or look. No edits or publishing.
- **Small edit.** Read the affected rules and component sections. Compare before and after, including neighbours, shared styles and affected states. For pages check desktop and phone. Recheck fixes. This verifies only that scope.
- **Build or redesign.** Apply the rules below throughout. Declare `<meta name="page-type">` per page and `page-look` for a nondefault look. Only if none of eleven types fits, use `free` with `page-type-why` (one sentence) and `page-look`. Choose the art direction and improve the weakest part of the render.
- **Release.** Complete delivery review even for a small change. Follow [publish.md](publish.md) for deployment, Website Library labels and icons, source records and live checks. For access alone see “Protected pages”.

**When revising, change only what I asked for.** List other problems. Leave all other styling, wording and order alone. Keep every link, field and heading. Name every changed region at delivery. Only a whole-piece revamp / 重做 / 推倒重来 invokes the revamp skill. Then anything may change, subject to the look, Restraint and Avoid.

## The look follows the purpose (decided 2026-11-17)

My instructions for a site win. If unsure, a reader deciding something at work gets a report, everyone else a showcase.

- **Report.** Decide or learn from data (research, briefs, market and data atlases, decisions, data slides and documents). Economist-inspired editorial, light only, white with a falcon-copper rule, one system sans, one blue accent. Are finding and evidence visible at once?
- **Showcase.** Enjoy, show, welcome or use at home (home pages, hubs, travel, history and story atlases, catalogs, 图鉴, games, films, personal dashboards and tools). One subject, its colours, one display face, texture and motion where useful. Dark allowed. Would it sit beside `shelf.md`?
- A map leads both an investment atlas (report) and an animal atlas (showcase). Tools and dashboards keep kit controls under either look and default to the `tool` and `dashboard` checks.

## Report look (house style decided 2026-10-03, fonts revised 2026-10-14)

See [page-rules.md](page-rules.md) “Report look” for palette, fonts, density, annotation, Office and **Interaction**. Entity marks and mentions open details on tap or click. Hover is extra.

## Rules for every page

Read the matching sections of `page-rules.md` for any medium. For a whole page read all common rules and the chosen look.

- **First screen.** Desktop and phone follow the type. Reports open with conclusion headline, verdict and visual or key number. Showcases open with one full scene, title and one way in. Tools show the working control and real result. Dashboards open on the numbers, with no headline sentence and no explanations.
- **Type and colour**, **Phones and legibility**. Kit scale, no SimSun, never colour alone. Text contrast ≥4.5:1, chart marks ≥3:1. Benchmark iPhone 18 Pro Max Safari 440×760 visible, still works at 375.
- **Interaction feel.** Respond within 150 ms without jumping. Keep selection visible. Use `types.md` for outside clicks, Back, Close, URL state and hosted `page.js`.
- **Honesty.** Report figures and tables need source lines. Showcase may omit them. Label illustrative data 示例 under either look.

### Read by output

Combine applicable rows. Platform skills own technical constraints, this skill the look.

| Output | Read |
|---|---|
| Website | `web.md` for kit, matching skeleton, type sizes, detail, sound, performance and large jobs. Before building with the kit, read `page-rules.md` “Kit”, then `kit-reference.md` “Behaviour that surprises people” and the components used |
| Report page | `web.md`, relevant kit sections and `charts.md` |
| Dashboard (看板) | `dashboard.md`, relevant kit sections and `charts.md` |
| Showcase page | Open the screenshots in `shelf.md` before designing. Follow `showcase.md`, `images.md` and the kit components reused. Before changing a personal collection site read [qc-site's collection rules](../qc-site/references/collection-sites.md) |
| Artifact or local single-file HTML | `artifact.md`, kit sections above and artifact-design for Artifacts |
| Any map or film, including embedded | `maps.md` or `film.md` respectively, including their checks |
| Canvas (画布, 白板, 全景图, 流程全图) | `canvas.md` and the diagram route for connectors |
| Charts in any medium | `charts.md` rules, style, fonts and applicable implementation, plus dataviz for form and interaction where available |
| Diagrams | `diagrams.md` and diagram-design |
| Slides or documents | `slides.md` (HTML deck by default) or `docs.md` (HTML, Word, PDF). Use pptx, docx or pdf for file contracts |
| Hero, cover or illustration | `images.md` |
| Desktop apps including Falcon Toolkit | `app.md` |
| Any prose, captions, slide text or narration | Always `writing.md`. Use de-ai for a full pass |

## Restraint (what I keep deleting)

Both looks exclude vanity counters, versions, build or generation stamps, “generated by”, “data notes”, disclaimers, sync or system status, tool or model names on cards. Hints get one line once. Keep KPIs only when the reader would act. Reports have no slogans, taglines or mottos and subtitles only for measure, unit and period. A showcase home or hub may use one line in its own voice.

Keep search or filter counts in the control. Keep period, units, sources and the publication date (in the meta line). Give caveats once beside their number or in method and sources, never as banners. Rebuilds keep every fact, number and source (see Honesty). Move decorative totals into a table or method. Remove or justify each `shoot.py --look` restraint hit.

## Avoid (the "AI look")
Purple or blue gradients, glassmorphism and glows used as decoration; emoji as icons or bullets; every block in a rounded card; everything centered; a heading over every paragraph; icons that carry no meaning; filler statistics; stock-photo collages; glossy photorealistic AI scenes next to flat charts.
In the showcase look a gradient, a glow or a cinematic image is welcome when it belongs to the subject's scene; the rest of the list still holds.
The words have their own AI look: `writing.md`, and the de-ai skill for a full pass.

## Corrections
A correction I give on one site is recorded with that site (its qc ledger or STATE.md) and fixed there. It becomes a rule in this skill only when the same thing comes up on a second site or I say it is general; a choice I make for one piece ("这次用这个字体") is not a rule for the next. A promoted rule that can be measured becomes a check in `scripts/shoot.py`; a sentence is the fallback.

## Before delivery

Always follow [review.md](review.md). For pages run `shoot.py` and `page_check.py`, the type and component checks, visual review, click test wherever there are controls and the checklist. Keep all applicable qc-site, qc-gates and marathon checks. Anything published, shared or delivered as finished needs the verdict in §3. Close with one plain line giving type and look, checks passed, controls clicked, reviewer and verdict. State any gaps.
