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
Reports, maps, stories and catalogs show a film at least as wide as the text column, with its poster and a play button that opens the same full-window player. In a drawer or card use a poster. Inline tutorials may fill the text column.

## Files
Follow the media-standard skill for frame rate, resolution and encoding. Give every film a poster (a frame of the film, not a title card), a `<track>` of subtitles when it has speech, and `preload="none"` until it is opened.

## Check
Run `python scripts/page_check.py <page | URL>` (add `--login` for a protected site). It checks sound before a tap and film size after play, including inside details. On pages with `data-k-play`, read `film_checks` in each view's JSON. Each failure includes a fix.

- **Sound.** The page must play the very file that passed the sound check (qc-film's `film.audio`, which also catches silence and wrong loudness). For each film compare the `file` that `page_check.py` prints with the checked one: same size and SHA-256. The script also plays each film with the browser muted, at the opening and then at 25, 50 and 75% until it finds sound data. A film with none fails (`film-sound-…`), and one it could not play is `unfinished` (未核). This is separate from the mute button, which it may skip. A film silent on purpose carries `data-k-silent` on its play control or `<video>`.
- A fresh `#watch=` link opens paused. Back closes it and stays on the page.
- On desktop, Esc closes the player after clicking each of Chrome's play and mute buttons.
- Focus stays inside the player through 1, 3 and 6 Tabs. Esc closes it each time.
- After Enter opens a film, Esc returns focus to a play control for that film. Forward followed by Esc does the same.
- With subtitles and two films, switching films disables the removed tracks and leaves at most one track showing.
- From a lower play control, opening and closing with Esc or Back preserves the page position within 2 px.

Check `unfinished` and `notes` for skipped cases. Then run `shoot.py` and follow `review.md`.
