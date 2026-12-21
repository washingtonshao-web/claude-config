# Page types (decided 2026-12-14)

Every page I will look at (a Falconshire site, an Artifact, a local HTML page) is built as one of eleven types. The type fixes the skeleton: what the first screen carries and how details open and close. The look (SKILL.md) fixes the style. Pick the type before building, say it in your first line of work, and write it into the page's `<head>`:

```html
<meta name="page-type" content="map">
<meta name="page-look" content="report">   <!-- only when it differs from the type's default look -->
```

Review (`review.md`) and both post-release checks (`publish.py` and Publisher's `pages_commit.py`) read the type from each page. The home type describes the site, but a map site's method page can be a report. Artifacts and Falconshire sites use the same list.

| Type (id) | Use it when | First screen | Main interaction | Default look | Details |
|---|---|---|---|---|---|
| 研究报告 `report` | The reader must judge or decide | Conclusion headline, the verdict, one key chart | Read down; chart marks and names open cards | report | `web.md` "Research report" |
| 看板 `dashboard` | Opened again and again to see the same numbers, refreshed | The numbers and charts themselves; above them only the switches | Switch the range, open a row or mark | dashboard | `dashboard.md` |
| 工具 `tool` | Something is worked out or looked up from what the reader enters | The working control with a real result | Change an input and the result changes at once | tool | below |
| 全屏地图 `map` | Data or things are spread over places | The map fills the window under the nav bar; cards float on its right | Zoom, filter, open an item | showcase; a data atlas sets `page-look` to report | `maps.md` |
| 图鉴 `catalog` | Many items of one kind | A cover scene or the filter bar, then the photo grid | Search, filter, open an item | showcase | `web.md` "Catalog" |
| 影片 `film` | People come to watch | One frame of the film fills the window, with the title and a play button | Play fills the whole window; more films in rows below | showcase | `film.md` |
| 故事 `story` | One thing told in order | One scene fills the screen with the title over it | Scroll, or step through | showcase | `showcase.md` |
| 门户 `hub` | It leads to other pages | One scene and the ways in | Choose one | showcase | `showcase.md` |
| 幻灯 `slides` | Presented in person | A 16:9 stage scaled to the window | Page through | report | `slides.md` |
| 画布 `canvas` | A whole system or process must be seen at once and then explored | The whole board fitted to the window under a slim bar: the system's shape, its zones and the main path | Zoom, fly to a zone, open a node | report; a board made to enjoy sets `page-look` to showcase | `canvas.md` |
| 游戏 `game` | Played | The playable picture, one step from starting | Play | showcase | `web.md` "Game" |

**None fits:** design it freely. Write `<meta name="page-type" content="free">` and one sentence of why in `<meta name="page-type-why" content="…">`, set `page-look`, and the page gets the general checks only. Do not bend a page into a type it does not fit, and do not use `free` to step around a type that does fit.

## What a type adds to its skeleton
- **tool:** state lives in the URL (inputs, filters, the chosen tab), so a result can be sent to someone. No intro text above the control.
- **dashboard:** numbers first; no headline sentence, explanations or disclaimers; the update time once; how it is computed folded at the bottom (`dashboard.md`).
- **catalog:** detail opens in a drawer (a bottom sheet on phones) and closes on a click outside it; the grid keeps its scroll position.
- **story:** the reader always sees where they are (a step count or a thin progress line). A map or film inside a story follows the map or film rules for that block.
- **hub:** every destination is visible and grouped on the page; nothing is reachable only through search.
- **canvas:** the page never scrolls, only the board moves; nothing is on screen under 12 px at any view it rests on; the zones are also an index and a path (上一步 / 下一步); cards open in window space (`canvas.md`).
- **game:** silent until the first tap (`web.md` "Sound"); the kit only for menus and overlays.

## Defaults for every type
The behaviour is one hosted file, `https://tiles.falconshire.com/kit/page.js` (`K.detail`, `K.sheet`, `K.theater`, `K.view`; calls in `kit-reference.md`). Load it on any page that opens details or plays a film, and call it; never rewrite this logic per site, so a fix reaches every site at once.

**Closing a detail.** The kind of surface decides what a click outside does:

| Surface (`kind`) | Click outside | Another mark | Esc and browser Back |
|---|---|---|---|
| Floating card beside its mark (`card`) | Closes, and the click still does what it would have done | Switches in place | Close |
| Panel that holds the list, beside or over a map (`panel`) | Empty map returns to the list | Switches in place | Back to the list |
| Drawer over the content (`drawer`) | Closes | Switches in place | Close |
| Phone bottom sheet (`sheet`) | Drops to its lowest rest; does not close | Switches, height unchanged | Close |
| Full-window film player (`player`) | Stays: a click is play or pause | n/a | Close |
| A card being typed in, or with something playing | Stays | Stays | Close; what was typed is kept |

A click outside means press and release both outside the surface with under 3 px of movement (10 px for a finger). Dragging a map, scrolling and releasing a text selection outside are not clicks. Focus returns to the mark that opened the detail.

**The address names what is open.** Opening an item writes it to the URL (`#kyoto`); a map adds its view (`#kyoto@6/35.01/135.77`). So the link can be sent, a reload keeps the card, and browser Back closes it instead of leaving the site. Switching items replaces the history entry: one Back closes.

**Other defaults** (owner's repeated requests, 2026-11 to 2026-12):
- Tabs, version switches and language switches sit at the top right. One language per view: all Chinese or all English, with the switch for the other.
- On a page that scrolls, a card travels with its mark. A panel fixed to the window belongs to the map type only.
- A card is a key number or two, a small picture or chart, and at most three lines of text; no sentence repeated on every card. An item with nothing worth opening is not clickable.
- Search appears when a page lists more than about 30 items, and then stays pinned at the top of its panel or under the header. Fewer items need no search box.
- A film on any type of page is shown at least as wide as the text column, and its play button opens the full-window player (`film.md`). Only a preview belongs in a drawer or small card.
