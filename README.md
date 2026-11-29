# Infernalist slides

A poe2db-style Infernalist ascendancy tree that you walk node by node, one slide at a
time. Skeleton only - the slide text is empty until you say what goes on each one.

Everything is local (tree art, node icons, popup chrome, Fontin fonts), so it runs offline.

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

- Slide 1 - the whole tree, no text.
- Slides 2-10 - Altered Flesh, Beidat's Gaze, Beidat's Will, Beidat's Hand,
  Demonic Possession + Mastered Darkness, Loyal Hellhound, Grinning Immolation,
  Bringer of Flame, Pyromantic Pact.
- Slides 11-14 - the in-game tree screenshot on the left with every notable numbered,
  and a second screenshot on the right.

Tooltips are always on screen - no hovering. The three Beidat's nodes show two stacked
tooltips, 1.0 on top and 0.5 dimmed underneath. A node whose only tooltip is a
screenshot gets it full size instead (Pyromantic Pact).

## Node numbers on the screenshot

Positions were solved by template-matching the real node icons against the screenshot,
so they sit within about a pixel. Numbered top to bottom:

| # | Node | # | Node |
| --- | --- | --- | --- |
| 1 | Grinning Immolation | 6 | Altered Flesh |
| 2 | Demonic Possession | 7 | Mastered Darkness |
| 3 | Loyal Hellhound | 8 | Beidat's Hand |
| 4 | Pyromantic Pact | 9 | Beidat's Gaze |
| 5 | Bringer of Flame | 10 | Beidat's Will |

Seething Body has no number - it is gone in 1.0, and the screenshot has no medallion
where it used to sit.

## Adding content

Top of the script block in index.html:

    const NOTES    = { "18348": ["first line", "second line"] };
    const VERSIONS = { "36564": { "1.0": [...], "0.5": null } };
    const ORDER    = ["18348", ["25239", "61267"], ...];
    const COMPARE  = [ { circle: [1, 8], right: "assets/reference/foo.png" }, ... ];

A string in ORDER is one node on a slide; an array puts several on the same slide,
zoomed to fit. VERSIONS gives a node two stacked tooltips - the first key renders
highlighted, the rest dimmed; `null` falls back to the scraped 0.5 text, and
`{ img: "..." }` shows a real screenshot instead. COMPARE drives slides 11-14:
`circle` is the list of numbers to ring in red, `right` is the screenshot beside it.

Everything poe2db serves is 0.5 data (their page banner says 0.5.0), so any 1.0 line
has to come from you.

## Where the tree comes from

python scrape/scrape_poe2db.py Infernalist

pulls the live poe2db page: the background illustration, connection geometry, node icons
and each node's tooltip. Pass another ascendancy name to do the same for it.
