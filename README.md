# Infernalist — what changed

A poe2db-style interactive ascendancy tree, wrapped in a slide deck about how the
Infernalist's nodes changed patch to patch.

Everything is local: the tree art, the node icons, the popup chrome and the Fontin
fonts are all downloaded, so the deck works with no network.

## Run it

```
python serve.py
```

Opens <http://localhost:8772/>. (Needs a server — the page fetches `data/*.json`,
which `file://` blocks.)

## Controls

| Key | Does |
| --- | --- |
| `←` `→` / space | previous / next slide |
| `T` | jump to the full tree |
| click a node | pin its tooltip open (click again or `Esc` to release) |
| `G` | green-screen background for OBS chroma key |
| `L` | laser pointer |
| `Home` / `End` | first / last slide |

`http://localhost:8772/?pin=13174#2` deep-links to a node with its tooltip already open.

## What's in the deck

1. Title
2. **The tree** — all 22 nodes, hover for the full poe2db tooltip. The version
   scrubber rewrites every tooltip to how it read on that capture date.
3. Timeline of all 11 captures
4. A section per patch boundary that actually changed something, then one slide
   per changed node with a before/after word-level diff
5. The nodes that never moved

## Where the data comes from

poe2db renders each ascendancy as one inline `<svg id="passive_skill_tree">`: a
3000×3000 background illustration, the connection geometry, and per node an icon
plus a `data-hover` URL serving the tooltip HTML. History comes from the Wayback
Machine's captures of the same page — node ids are stable across patches, which is
what makes a real diff possible.

```
scrape/scrape_poe2db.py    live page -> assets/ + data/nodes.json (tooltips, geometry)
scrape/scrape_history.py   every Wayback capture -> data/versions/*.json
scrape/build_diff.py       versions -> data/changes.json
```

Re-run in that order to refresh. `scrape/.cache/` holds the raw archived HTML so
reruns don't re-hit the Wayback Machine.

Mods are compared as a multiset, so poe2db merely reordering a node's lines is
reported as "reordered" and never as a balance change.

### Another ascendancy

```
python scrape/scrape_poe2db.py Chronomancer
python scrape/scrape_history.py Chronomancer
python scrape/build_diff.py
```

## Files you edit by hand

- **`data/commentary.json`** — your talking points, keyed by transition then node id.
  Empty strings render nothing, so fill them in as you go. The slide already shows
  the old vs new wording; this is for the *why*.
- **`data/patches.json`** — patch labels and the blurb on each section opener.
  Capture dates are when the Wayback Machine crawled poe2db, **not** when the patch
  shipped, so the era labels are a best guess — check them before recording.

## Caveats

- Node positions come from the current tree for every version, so the layout stays
  put while you scrub. Early captures had a slightly different viewbox (2836 vs
  3000); names and mod text are per-version and exact.
- Only what poe2db published is here. A change made and reverted between two
  captures is invisible.
