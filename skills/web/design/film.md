# Film pages (decided 2026-12-14)

A film page is a place to watch. The model is Netflix: a full-window picture to choose from, and a player that takes the whole window. Four of six film sites measured on 2026-12-13 played at half the window's width or less, because the film had been put into a catalog drawer or a report figure.

Reference: 历史动画短片 `history-films` (the cover fills the first screen; playing fills the window).

## Browse (the page)
- **First screen:** one frame of the main film fills the window edge to edge. Over it, bottom left: the title, one line, and a 播放 button; nothing else. A silent, muted preview loop behind the title is allowed when it is light (under 3 MB) and the still shows first.
- **Below:** rows of the other films, one row per series or theme, 16:9 thumbnails with title and length under each. A row scrolls sideways; arrows on desktop, a swipe on phones. With one film, the page is the first screen plus its chapters and a short description below.
- A thumbnail or the 播放 button opens the player. Nothing plays inside the row, a drawer or a card.

## Player (`K.theater` in the hosted `page.js`)
- It covers the whole window: black ground, the frame as large as it fits, never cropped (`object-fit: contain`), no site chrome around it. On a phone it covers the screen; turned sideways the picture fills it.
- A back arrow and the title sit at the top left and fade after 3 seconds without a pointer move; the browser's own controls carry play, seek, volume, subtitles and full screen.
- Esc, the back arrow and browser Back all return to the page at the scroll position it had. The address names the film (`#watch=silk-road`), so the link opens it.
- Sound starts only from the viewer's tap. A link that opens a film shows the player paused on its poster.
- When a film ends, the next one in its row is offered; otherwise the player closes.

```html
<button data-k-play="silk-road" data-src="media/silk-road.mp4" data-poster="media/silk-road.webp" data-title="丝绸之路">播放</button>
<script src="https://tiles.falconshire.com/kit/page.js"></script>
<script>K.theater();</script>
```

## A film on another type of page
Reports, maps, stories and catalogs show a film at least as wide as the text column, with its poster and a play button that opens the same full-window player. Never a film in a drawer, a popup or a card narrower than half the window.

## Files
Follow the media-standard skill for frame rate, resolution and encoding. Give every film a poster (a frame of the film, not a title card), a `<track>` of subtitles when it has speech, and `preload="none"` until it is opened.

## Check
`python scripts/page_check.py <page | URL>` (it reads `page-type`): after the first play control is pressed the picture fills the window (its box reaches the window's width or height and the player covers the window), nothing is audible before a tap, and Esc and Back return to the page without moving it. Then `shoot.py` and the verdict in `review.md`.
