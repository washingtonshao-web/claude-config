# Canvas (画布): one board that explains a whole system

A canvas page is one board the reader pans and zooms: how the parts of a system or process connect, seen whole first and then explored. Type `canvas` (`types.md`). Use it when the connections matter more than any one part and the reader should hold the whole thing in their head. Read downwards in order is a `story` or a `report`; places are a `map`; nine boxes or fewer are a diagram inside another page (`diagrams.md`).

The one mistake to avoid: a report cut into panels and shrunk to fit. A board is drawn for the overview first; reading-size content is revealed by zooming in or opening a card.

## 1. Draw the overview first
Write this as a comment at the top of the page before any layout, then build from it.
- **Shape:** the system's shape in one phrase: a line, a loop, a funnel, layers, a hub with spokes. The overview is that shape, drawn large. Test: with every label removed, can you still see where it starts, where it ends and where the main path runs?
- **Real topology:** forks, merges and loops are drawn as they are. A system straightened into one line hides what a newcomer most needs (which work skips which stage), and equal blocks strung on a line are panels again. A route that is short is drawn short; the step that actually produces the thing is on the figure.
- **Sentence:** what a colleague should be able to say after ten seconds on the overview. It is the board's verdict line, placed with the title (conclusion first, as on any report).
- **Zones:** 5 to 7, each one stage or part of the system. More than that is a second board.
- **What the overview shows:** the title and verdict, the trunk (the main path), a start mark and an end mark, and each zone as a visible territory: its number, its title (what happens there, as a finding), one key number, and its main cards.
- **The overview shows what can be opened.** Inside each territory its 4 to 7 main nodes are drawn by name, as shapes that look pressable, in the zone's own form in miniature, with a plain way in (「放大看 ›」 and the number of cards). A click on one flies in and opens it. A zone that is only a title on a line gives the reader nowhere to click and hides that anything lies beneath: that is a diagram, not a canvas. Sentences, small numbers and secondary nodes stay hidden until the zone level.
- **One direction.** The main path runs one way (left to right, or top to bottom on a phone). Parallel routes are lanes side by side that split once and merge once; no line runs back against the flow except a short, labelled return.

This is the same rule as my other pages: the first screen is one picture, not a layout. Here the picture is the system.

## 2. Three levels, and nothing drawn that cannot be read
| Level | When | Shows |
|---|---|---|
| Overview | The opening view, the whole board fitted | Section 1's list |
| Zone | One zone fills the window | Its nodes, arrows with labels, numbers, short notes |
| Detail | Closer, or a card | The evidence: exact settings, commands, limits, measured values with dates |

- **Things gain detail; they do not move.** A zone's title and number stay where they are at every level.
- **Rule of 12:** at any view the board rests on, no text is on screen under 12 px (11 px without Chinese). Text that would be smaller is hidden at that level, or swapped for a larger summary label. Tiny grey texture is the tell of a shrunken report. `board_check.py` measures this.
- **Sizes come from the fit scale.** With the board fitted to a 1440 px window at scale s: board title at least 28/s board px, zone titles at least 18/s, key numbers at least 16/s. Keep s at 0.25 or more (a board up to about 5,700 px wide); a wider board has too much on it. These titles are the one place sizes leave the kit scale, like a showcase site title.
- **Lines survive the overview:** the trunk is at least 2 px on screen and branches 1 px at every zoom (`vector-effect: non-scaling-stroke`, or widths divided by the scale). Arrow labels and secondary arrows appear from the zone level.
- **Budget:** at most 9 nodes in a zone and about 50 on the board. What does not fit goes into a card, or the board is split.

## 3. What it is drawn with
- **Ground:** the page's paper (white under the report look), never a grey desk. A zone is a territory: a light tint or a hairline, with its number and title set large in its corner. No bordered panels, no shadows, no uniform cards.
- **Boxes only for things:** a node the reader can open gets a box. Labels, numbers, notes and titles sit free. If more than about a third of the text is inside boxes, it has turned back into cards.
- **One trunk:** the main path is the thickest line and the only one in the accent. Branches are thinner and ink-grey; exceptions and returns are dashed and say in a word what they are (被收回, 超时). Colour is never the only signal.
- **Each zone takes the form of its content:** a decision is a tree, waiting is a timeline, a retry is a loop, a comparison is two bars, a lookup is a table. Six zones that all look alike mean the forms were not chosen.
- **Arrows:** one direction each, right angles with rounded elbows, as few crossings as possible, and a label wherever the relation is not obvious ("排队", "直接取回"), never "uses". Connector craft follows the diagram-design skill.
- **Two readers, one board:** the overview and the zone level use plain words a newcomer knows; every term is in the legend. The expert's facts (protocol, port, setting name, limit, the function that decides) live at the detail level and in cards, so neither reader wades through the other's text.
- **The board and its cards agree:** a rule stated large on the board is the card's rule in fewer words, with its scope ("new films", "cloud jobs", "this test clip"). A flat claim on the board that its own card qualifies is the commonest error a reviewer finds; read every board line against its card before review.
- **Legend:** fixed to the window behind one button, never floating on the board. It lists every line style, shape and tint in use, and the terms.
- **Look:** a work system takes the report look (editorial palette, system sans, light only). A board made to enjoy takes a world from its subject (`showcase.md`); the levels, sizes and budget stay the same.

## 4. Moving around
- Opens on the whole board. Minimum zoom is the fit; maximum is about twice reading size. Panning stops at the board's edge plus a margin, so nobody ends up in empty space.
- The wheel zooms at once toward the pointer and one drag pans (`maps.md`, Interaction); two fingers pinch; `+`, `-`, `0` and the arrow keys work. Every gesture also has a button: `+`, `−`, 全图.
- **Index:** the zones as chips in the top bar; a chip flies to its zone. **Path:** 上一步 / 下一步 walk the zones in reading order and show where the reader is (3 / 7); the overview is home. A corner minimap is optional and only for a board more than about three windows wide at zone level.
- A click on a zone at the overview flies into it. A click on a node at reading size opens its card (`K.detail`, `types.md`: a card beside the mark, a sheet on phones, in window space and never scaled with the board). A node still too small to read flies first, then opens.
- Flights take 300 to 600 ms, eased, and a jump of more than one window pulls back before it closes in; instant under reduced motion. (The 300 ms limit elsewhere is for panels, not for a camera crossing a board.)
- The address names the zone or the open item, so a link lands there. Back steps up: card, zone, overview.

## 5. Phones
A fitted board on a phone is a few centimetres of texture, so the phone gets its own overview: the same zones as a portrait figure with the trunk running down, titles readable, each zone one tap target. Inside a zone the content is laid out for the phone's width at reading size. The index and 上一步 / 下一步 sit in a bottom bar inside the safe area; all targets 44 px.

## 6. Building it
- One world element moved with a CSS transform; nodes in HTML, connectors in SVG; no framework or library is needed under about 200 nodes. Put `will-change: transform` on only while the board is moving, or text stays soft.
- A root attribute carries the level (`data-level="overview|zone|detail"`), switched at two thresholds with a little hysteresis, and CSS decides what each level shows.
- Lay the board out from a list of zones and nodes, not by hand-placing pixels, so adding a node does not mean redrawing its neighbours.
- Nodes are real buttons in reading order; without JavaScript, and in print, the zones stack in that order.
- Mark it for the checks: `data-k-board` on the board, `data-k-zone` on each control that flies to a zone, `data-zone` with the same name on that zone's territory on the board, `data-k-item` on each node that opens (a node drawn again in miniature at the overview carries the same name).
- The first board built this way is `curiosity-galaxy/out/gpu-pool/` in the `pages` repo. Start from its engine; move the engine into the kit when a second board is built.

## 7. Check
- `python scripts/page_check.py <page>` runs the board's measurements with the type contract (`board_check.py`; publishing and marathon run the same): the page does not scroll, nothing under the floor at the opening view or at any zone the index flies to, at most 90 pieces of text at the overview, every zone shows at least 4 of its nodes as things to press at the desktop overview (all of them when it has fewer), a click on a zone goes into it. It warns, for the eye to judge, when a zone has no way-in label, starts behind the zone before it, or the board is fitted under 0.25. Then `shoot.py` and `wheel_check.py --map "[data-k-board]"` as for any page (`review.md`); `board_check.py <page> --shots DIR` saves a screenshot of every stop.
- Look at three screenshots before anyone else does: the overview, one zone, one card. Shrink the overview to a quarter: the shape and the zone titles should still read. Fix by removing before adding; expect two to four rounds of look and fix.
- The reviewer's first question for a canvas: from the overview alone, what does this system do, where does it start and end, and what are its parts?
