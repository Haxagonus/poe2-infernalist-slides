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
  Bringer of Flame, Pyromantic Pact + Seething Body.

- Slide 11 - the in-game ascendancy screenshot, parked here for reference until you
  say where it should go. Path is the REFERENCE const; set it to null to drop the slide.

Tooltips are always on screen - no hovering. The three Beidat's nodes show two stacked
tooltips, 1.0 on top and 0.5 dimmed underneath.

## Adding content

Top of the script block in index.html:

    const NOTES    = { "18348": ["first line", "second line"] };
    const VERSIONS = { "36564": { "1.0": [...], "0.5": [...] } };
    const ORDER    = ["18348", ["25239", "61267"], ...];

A string in ORDER is one node on a slide; an array puts several on the same slide,
zoomed to fit. VERSIONS gives a node two stacked tooltips - the first key renders
highlighted, the rest dimmed. Everything poe2db serves is 0.5 data (their page banner
says 0.5.0), so any 1.0 line has to come from you.

Node ids are in data/nodes.json. Tell me what you want on a slide and I'll put it here.

## Where the tree comes from

python scrape/scrape_poe2db.py Infernalist

pulls the live poe2db page: the background illustration, connection geometry, node icons
and each node's tooltip. Pass another ascendancy name to do the same for it.
