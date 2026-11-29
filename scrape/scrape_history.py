#!/usr/bin/env python3
"""Pull every archived version of a poe2db ascendancy page and emit per-version data.

The Wayback Machine has snapshots of poe2db.tw/us/<Ascendancy> going back to the
0.1.0 launch week. Each snapshot contains the same two things we care about:

  * <svg id="passive_skill_tree">  -- node ids, positions, icons, frame type
  * a card list underneath it      -- node name + mod text, keyed by node id

poe2db's markup drifted between 2024 and now (single vs double quotes, lowercase
viewbox, data-hover going from "?t=PassiveSkills&id=N" to a cdn cache URL), so
every regex here is deliberately tolerant.

Node ids are stable across patches, which is what makes a real diff possible.

Usage:  python scrape_history.py [Ascendancy] [--lang us]
Writes: data/versions/<YYYYMMDD>.json  and  data/versions/index.json
"""
import argparse
import gzip
import io
import json
import os
import re
import sys
import time
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
VERSIONS = os.path.join(DATA, "versions")
CACHE = os.path.join(ROOT, "scrape", ".cache")


def fetch(url, referer=None):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,*/*",
        "Accept-Encoding": "gzip",
        "Referer": referer or "https://poe2db.tw/",
    })
    with urllib.request.urlopen(req, timeout=90) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding") == "gzip" or raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
    return raw.decode("utf-8", "replace")


def cached(url, key, referer=None):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, key + ".html")
    if os.path.exists(path) and os.path.getsize(path) > 2000:
        with open(path, encoding="utf-8") as f:
            return f.read()
    html = fetch(url, referer=referer)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    time.sleep(1.0)
    return html


def unwayback(url):
    """Strip the /web/<ts>id_/ prefix Wayback wraps around archived asset URLs."""
    return re.sub(r'^https?://web\.archive\.org/web/[^/]+/', '', url or '')


def text_of(html):
    html = re.sub(r'<br\s*/?>', ' ', html)
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html)).replace('&amp;', '&').strip()


def snapshots(page):
    """CDX list of archived captures, oldest first."""
    url = ("http://web.archive.org/cdx/search/cdx?url=%s&output=json"
           "&fl=timestamp,statuscode&filter=statuscode:200&limit=400" % page)
    rows = json.loads(fetch(url))
    return [r[0] for r in rows[1:]]


def parse_svg(html):
    """node id -> geometry/icon/slug, from the inline passive tree svg."""
    a = html.find('id="passive_skill_tree"')
    if a < 0:
        return {}, None, None
    a = html.rfind("<svg", 0, a)
    svg = html[a:html.find("</svg>", a) + 6]

    vb = re.search(r'viewbox=["\']([-\d. ]+)["\']', svg, re.I)
    viewbox = [float(v) for v in vb.group(1).split()] if vb else None

    bg = re.search(r'<image\s+x=["\'](-?[\d.]+)["\']\s+y=["\'](-?[\d.]+)["\']\s+'
                   r'width=["\'](\d+)["\']\s+height=["\'](\d+)["\']\s+'
                   r'xlink:href=["\']([^"\']+)["\']', svg, re.I)
    background = None
    if bg:
        background = {"x": float(bg.group(1)), "y": float(bg.group(2)),
                      "w": float(bg.group(3)), "h": float(bg.group(4)),
                      "url": unwayback(bg.group(5))}

    frames = {m.group(1): (int(m.group(2)), int(m.group(3))) for m in re.finditer(
        r'<image\s+id=["\'](\w+)["\']\s+width=["\'](\d+)["\']\s+height=["\'](\d+)["\']', svg, re.I)}

    # icon image immediately precedes its <a><use></a> in every version
    pat = re.compile(
        r'<image(?:\s+class=["\']circle-image["\'])?\s+x=["\'](-?[\d.]+)["\']\s+'
        r'y=["\'](-?[\d.]+)["\']\s+width=["\'](\d+)["\']\s+height=["\'](\d+)["\']\s+'
        r'xlink:href=["\']([^"\']+)["\']\s*/>\s*'
        r'<a\s+xlink:href=["\']([^"\']*)["\']\s*>\s*<use\s+x=["\'](-?[\d.]+)["\']\s+'
        r'y=["\'](-?[\d.]+)["\']\s+id=["\']n(\d+)["\']\s+data-hover=["\']([^"\']*)["\']\s+'
        r'xlink:href=["\'][^"\']*#(\w+)["\']\s*/>\s*</a>', re.I)

    out = {}
    for m in pat.finditer(svg):
        ix, iy, iw, ih, icon, slug, ux, uy, nid, hover, frame = m.groups()
        fw, fh = frames.get(frame, (150, 150))
        slug = slug.replace("&amp;", "&")
        name_slug, _, internal = slug.partition("#")
        out[nid] = {
            "id": nid,
            "slug": name_slug,
            "internal": internal,
            "frame": frame,
            "kind": "notable" if ("notable" in frame or "keystone" in frame) else "basic",
            "frame_w": fw, "frame_h": fh,
            "icon": unwayback(icon),
            "icon_file": unwayback(icon).rsplit("/", 1)[-1],
            "icon_x": float(ix), "icon_y": float(iy),
            "icon_w": int(iw), "icon_h": int(ih),
            "x": float(ux), "y": float(uy),
            "cx": float(ux) + fw / 2.0, "cy": float(uy) + fh / 2.0,
            "hover": hover.replace("&amp;", "&"),
        }
    return out, viewbox, background


def parse_cards(html):
    """The card grid under the tree: node id (or hover key) -> name + mod lines."""
    body = html[html.find('row-cols-1'):]
    cards = re.split(r'<div class="col">', body)[1:]
    by_id, by_hover = {}, {}
    for c in cards:
        c = c[:c.find('</div></div></div>') + 18] if '</div></div></div>' in c else c
        link = re.search(r'<div><a[^>]*data-hover="([^"]*)"[^>]*>([^<]*)</a></div>', c)
        if not link:
            link = re.search(r'<div><a[^>]*>([^<]*)</a></div>', c)
            if not link:
                continue
            hover, name = "", link.group(1)
        else:
            hover, name = link.group(1).replace("&amp;", "&"), link.group(2)
        mods = [text_of(m) for m in re.findall(
            r'<div class="(?:implicitMod|explicitMod|enchantMod)">(.*?)</div>', c, re.S)]
        icon = re.search(r'<img[^>]*src="([^"]+)"', c)
        rec = {"name": name.strip(), "mods": [m for m in mods if m],
               "icon_file": unwayback(icon.group(1)).rsplit("/", 1)[-1] if icon else None}
        m = re.search(r'id=(\d+)', hover)
        if m:
            by_id[m.group(1)] = rec
        if hover:
            by_hover[hover] = rec
    return by_id, by_hover


def detect_version(html):
    """poe2db stamps the current patch into a banner/image filename."""
    for pat in (r'banner_(\d+\.\d+\.\d+)', r'poe2/(\d+\.\d+)\b', r'[Vv]ersion[^\d]{0,8}(\d+\.\d+\.\d+)'):
        m = re.search(pat, html)
        if m:
            return m.group(1)
    return None


def build(html, label, when, source):
    svg_nodes, viewbox, background = parse_svg(html)
    by_id, by_hover = parse_cards(html)
    nodes = []
    for nid, n in svg_nodes.items():
        card = by_id.get(nid) or by_hover.get(n["hover"]) or {}
        n = dict(n)
        n["name"] = card.get("name") or n["slug"].replace("_", " ")
        n["mods"] = card.get("mods", [])
        nodes.append(n)
    nodes.sort(key=lambda n: (n["kind"] != "notable", n["name"]))
    return {
        "label": label,
        "date": when,
        "source": source,
        "poe2db_version": detect_version(html),
        "viewbox": viewbox,
        "background": background,
        "node_count": len(nodes),
        "nodes": nodes,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ascendancy", nargs="?", default="Infernalist")
    ap.add_argument("--lang", default="us")
    args = ap.parse_args()

    page = "poe2db.tw/%s/%s" % (args.lang, args.ascendancy)
    live = "https://" + page
    os.makedirs(VERSIONS, exist_ok=True)

    stamps = snapshots(page)
    print("archived captures:", len(stamps))

    index = []
    for ts in stamps:
        when = "%s-%s-%s" % (ts[0:4], ts[4:6], ts[6:8])
        url = "https://web.archive.org/web/%s/%s" % (ts, live)
        try:
            html = cached(url, ts, referer="https://web.archive.org/")
        except Exception as e:
            print("  !! %s %s" % (ts, e))
            continue
        v = build(html, when, when, url)
        if not v["nodes"]:
            print("  -- %s no tree in snapshot, skipped" % when)
            continue
        path = os.path.join(VERSIONS, ts[:8] + ".json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(v, f, indent=1, ensure_ascii=False)
        withmods = sum(1 for n in v["nodes"] if n["mods"])
        print("  %s  nodes=%-3d with-mods=%-3d poe2db=%s" % (
            when, v["node_count"], withmods, v["poe2db_version"]))
        index.append({"file": "data/versions/%s.json" % ts[:8], "date": when,
                      "label": when, "snapshot": url,
                      "poe2db_version": v["poe2db_version"],
                      "node_count": v["node_count"]})

    # current live page as the newest version. Its card grid keys off opaque cdn
    # hover URLs rather than node ids, so a few cards fail to join -- overlay the
    # authoritative per-node tooltip data that scrape_poe2db.py already pulled.
    html = fetch(live)
    today = time.strftime("%Y-%m-%d")
    v = build(html, "live", today, live)
    tips = os.path.join(DATA, "nodes.json")
    if os.path.exists(tips):
        with open(tips, encoding="utf-8") as f:
            auth = {n["id"]: n for n in json.load(f)["nodes"]}
        for n in v["nodes"]:
            a = auth.get(n["id"])
            if a:
                n["name"] = a["name"]
                n["mods"] = a["mods"]
        v["nodes"].sort(key=lambda n: (n["kind"] != "notable", n["name"]))
    path = os.path.join(VERSIONS, "current.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(v, f, indent=1, ensure_ascii=False)
    print("  %s  nodes=%-3d (live) poe2db=%s" % (today, v["node_count"], v["poe2db_version"]))
    index.append({"file": "data/versions/current.json", "date": today, "label": "live",
                  "snapshot": live, "poe2db_version": v["poe2db_version"],
                  "node_count": v["node_count"]})

    with open(os.path.join(VERSIONS, "index.json"), "w", encoding="utf-8") as f:
        json.dump({"ascendancy": args.ascendancy, "versions": index}, f, indent=1)
    print("wrote", len(index), "versions ->", VERSIONS)


if __name__ == "__main__":
    main()
