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
- Slides 2-12 - one per notable, zoomed in with the rest of the tree dimmed and the
  tooltip always on screen. Ordered left to right across the tree. The 11 small nodes
  are still drawn on the tree but are not walked.

## Adding content

Top of the script block in index.html:

    const NOTES = {
      "18348": ["first line", "second line"],
    };
    const ORDER = null;   // or ["18348", "36564", ...] to set your own slide order

Node ids are in data/nodes.json. Tell me what you want on a slide and I'll put it here.

## Where the tree comes from

python scrape/scrape_poe2db.py Infernalist

pulls the live poe2db page: the background illustration, connection geometry, node icons
and each node's tooltip. Pass another ascendancy name to do the same for it.
