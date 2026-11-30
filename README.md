# Infernalist slides

A poe2db-style Infernalist ascendancy tree that you walk node by node, one slide at a
time. Skeleton only - the slide text is empty until you say what goes on each one.

Everything is local (tree art, node icons, popup chrome, Fontin fonts), so it runs offline.

**Live:** https://haxagonus.github.io/poe2-infernalist-slides/ — GitHub Pages, serving
`main` at the repo root. Pushing to `main` redeploys it in about 40 seconds.

## Run it

    python serve.py

Opens http://localhost:8772/ . Needs the server - the page fetches data/nodes.json.

## Controls

| Key | Does |
| --- | --- |
| left / right arrow, space | previous / next slide |
| G | green-screen background for OBS chroma key |
| L | laser pointer |
| Home / End | first / last slide |

## Slides

- Slide 1 - title card: white MASSIVE on a red block over yellow CHANGES, with the
  wheel pushed right for balance. Edit the words in the `#title` markup.
- Slides 2-10 - Beidat's Gaze, Beidat's Will, Beidat's Hand, Altered Flesh,
  Demonic Possession + Mastered Darkness, Loyal Hellhound, Grinning Immolation,
  Bringer of Flame, Pyromantic Pact. Four of them carry a status line from NOTES -
  unchanged, changed or removed.
- Slides 11-20 - the in-game tree screenshot on the left with every notable numbered,
  and screenshots on the right. Driven entirely by COMPARE, so adding an entry adds a
  slide. Currently: 3 Pyromantic Pact with Archmage stacked under it,
  5 Demon Magus (+ gem bar), 4 and 8 Summon Infernal Hound (+ Loyal Pack), then 1 Infernal Covenant
  followed by its three choices - Beidat, Ghorr and K'Tash - with 1 ringed throughout.

Tooltips are always on screen - no hovering. The three Beidat's nodes show two stacked
tooltips, 1.0 on top and 0.5 dimmed underneath. A node whose only tooltip is a
screenshot gets it full size instead (Pyromantic Pact).

## Node numbers on the screenshot

Positions are read off the 1.0 screenshot itself, **not** derived from poe2db. 1.0 moved
several notables and added one, so poe2db's 0.5 layout no longer lines up - the old
derived positions put two markers on empty art. Eleven medallions, numbered top to bottom.

| # | 1.0 identity |
| --- | --- |
| 1 | Infernal Covenant (choose Beidat / Ghorr / K'Tash) |
| 2 | |
| 3 | Pyromantic Pact |
| 4 | Summon Infernal Hound (with 8) |
| 5 | Demon Magus |
| 6 | |
| 7 | |
| 8 | Summon Infernal Hound (with 4) - new in 1.0, no counterpart in poe2db's 0.5 data |
| 9 | |
| 10 | |
| 11 | |

Blank rows are nodes whose 1.0 identity has not been confirmed. Seething Body is not in
the list: it is gone in 1.0 and the screenshot has no medallion where it used to sit.

## Adding content

Top of the script block in index.html:

    const NOTES    = { "18348": ["first line", "second line"] };
    const VERSIONS = { "36564": { "1.0": [...], "0.5": null } };
    const ORDER    = ["18348", ["25239", "61267"], ...];
    const COMPARE  = [ { circle: [1, 8], right: "assets/reference/foo.png" }, ... ];

A string in ORDER is one node on a slide; an array puts several on the same slide,
zoomed to fit. VERSIONS gives a node two stacked tooltips - the first key renders
highlighted, the rest dimmed; `null` falls back to the scraped 0.5 text, and
`{ img: "..." }` shows a real screenshot instead. COMPARE drives every slide from 11 on:
`circle` is the list of numbers to ring in red; `right` is what sits beside it - one
path, or a list, stacked top to bottom. A list entry can also be an object:

    { label: '0.5 - before', before: true, dense: true,
      htmlFile: 'assets/reference/spell-totem-0.5.html' }
    { label: '1.0 - after', img: 'assets/reference/spell-totem-1.0.png' }

`htmlFile` inlines a gem tooltip scraped from poe2db (0.5 data) and styles it to sit
next to a game capture; `dense` shrinks it when it has too many lines to fit; `before`
dims the label. An entry with no `img` and no `htmlFile` renders a dashed placeholder.
`layout: 'row'` puts the panels side by side instead of stacked, and `wide: true`
drops the tree entirely so two full screenshots stay readable (notes move to a
two-column strip along the bottom). Otherwise the tree stays full size and the notes
overlay its lower edge. `notes` is a list of bullet points shown under the tree - plain HTML, so
`<b>` works. On the node slides the same thing comes from `NOTES`, keyed by node id
(or `id+id` for a paired slide), and `EXTRAS` hangs an extra tooltip panel off a node -
Reverie sits under Demonic Possession that way. An optional `note` labels a slide that has no screenshot yet.

Everything poe2db serves is 0.5 data (their page banner says 0.5.0), so any 1.0 line
has to come from you.

## Where the tree comes from

python scrape/scrape_poe2db.py Infernalist

pulls the live poe2db page: the background illustration, connection geometry, node icons
and each node's tooltip. Pass another ascendancy name to do the same for it.
