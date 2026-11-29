#!/usr/bin/env python3
"""Scrape a poe2db ascendancy page into local assets + data/nodes.json.

poe2db renders each ascendancy as one inline <svg id="passive_skill_tree">:
  * a 3000x3000 background <image> (the class illustration with the tree art)
  * <path>/<line> connection geometry between nodes
  * per node: a clipped <image> icon plus a <use> frame carrying data-hover,
    a URL serving the detailed tooltip HTML.

We pull all of that down so the slide site works fully offline.

Usage:  python scrape_poe2db.py [Ascendancy] [--lang us]
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
DATA = os.path.join(ROOT, "data")

# Popup chrome + fonts that the tooltip markup depends on. Keyed by local name.
UI_ASSETS = {
    "frame-small.webp": "https://cdn.poe2db.tw/image/Art/2DArt/UIImages/InGame/PassiveSkillScreenAscendancyFrameSmallCanAllocate.webp",
    "frame-large.webp": "https://cdn.poe2db.tw/image/Art/2DArt/UIImages/InGame/PassiveSkillScreenAscendancyFrameLargeCanAllocate.webp",
    "header-left.webp": "https://cdn.poe2db.tw/image/art/2dart/uiimages/ingame/ascendancypassiveheaderleft.webp",
    "header-middle.webp": "https://cdn.poe2db.tw/image/art/2dart/uiimages/ingame/ascendancypassiveheadermiddle.webp",
    "header-right.webp": "https://cdn.poe2db.tw/image/art/2dart/uiimages/ingame/ascendancypassiveheaderright.webp",
    "separator.webp": "https://cdn.poe2db.tw/image/item/popup/seperator-currency.webp",
}
FONTS = {
    "fontin-smallcaps.woff": "https://web.poecdn.com/font/fontin-smallcaps-webfont.woff",
    "fontin-regular.woff": "https://web.poecdn.com/font/fontin-regular-webfont.woff",
    "optimus-princeps-semibold.ttf": "https://web.poecdn.com/font/OptimusPrincepsSemiBold.ttf",
}

MOD_RE = r'<div class="(?:implicitMod|explicitMod|enchantMod)">(.*?)</div>'


def fetch(url, referer=None, binary=False):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "*/*",
        "Referer": referer or "https://poe2db.tw/",
    })
    with urllib.request.urlopen(req, timeout=45) as r:
        raw = r.read()
    return raw if binary else raw.decode("utf-8", "replace")


def download(url, dest, referer=None):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return False
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    data = fetch(url, referer=referer, binary=True)
    with open(dest, "wb") as f:
        f.write(data)
    return True


def abs_hover(url, lang):
    """data-hover is sometimes a cdn cache URL, sometimes a '?s=Data...' relative one."""
    if url.startswith("http"):
        return url
    return "https://poe2db.tw/%s/%s" % (lang, url.lstrip("/"))


def clean_tooltip(html, icon_map):
    """Make poe2db tooltip markup safe to inline: no navigation, local images."""
    # <a> wrappers around keywords -> spans (keeps the dotted-underline styling)
    html = re.sub(r'<a\s+([^>]*?)>', lambda m: '<span ' + m.group(1) + '>', html)
    html = re.sub(r'<a>', '<span>', html)
    html = html.replace("</a>", "</span>")
    html = re.sub(r'\shref="[^"]*"', '', html)

    def localise(m):
        leaf = m.group(1).rsplit("/", 1)[-1]
        return 'src="%s"' % icon_map.get(leaf, "assets/icons/" + leaf)

    html = re.sub(r'src="(https://cdn\.poe2db\.tw/[^"]+)"', localise, html)
    html = re.sub(r'\sloading="lazy"', '', html)
    return re.sub(r'\n\s*\n+', '\n', html).strip()


def text_of(html):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html)).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ascendancy", nargs="?", default="Infernalist")
    ap.add_argument("--lang", default="us")
    args = ap.parse_args()

    page_url = "https://poe2db.tw/%s/%s" % (args.lang, args.ascendancy)
    print("page:", page_url)
    page = fetch(page_url)

    a = page.find('<svg id="passive_skill_tree"')
    if a < 0:
        sys.exit("no passive_skill_tree svg found on page")
    svg = page[a:page.find("</svg>", a) + 6]

    vb = re.search(r"viewBox='([-\d. ]+)'", svg).group(1).split()
    viewbox = [float(v) for v in vb]

    # ---- background illustration -------------------------------------------
    bg = re.search(r'<image x="(-?[\d.]+)" y="(-?[\d.]+)" width="(\d+)" height="(\d+)" '
                   r'xlink:href="([^"]+)"/>', svg)
    bg_url = bg.group(5)
    bg_name = bg_url.rsplit("/", 1)[-1]
    download(bg_url, os.path.join(ASSETS, "tree", bg_name), referer=page_url)
    bg_box = [float(bg.group(1)), float(bg.group(2)),
              float(bg.group(3)), float(bg.group(4))]
    print("background:", bg_name, bg_box)

    # ---- connections --------------------------------------------------------
    conns = []
    for m in re.finditer(r"<path(?P<cls1>\s+class='black')?\s+d='(?P<d>[^']+)'"
                         r"(?P<cls2>\s+class='black')?\s+id='c(?P<id>[\w-]+)'/>", svg):
        conns.append({"kind": "path", "d": m.group("d"), "id": m.group("id"),
                      "black": bool(m.group("cls1") or m.group("cls2"))})
    for m in re.finditer(r"<line(?P<cls1>\s+class='black')?\s+x1='(?P<x1>-?[\d.]+)'\s+"
                         r"y1='(?P<y1>-?[\d.]+)'\s+x2='(?P<x2>-?[\d.]+)'\s+"
                         r"y2='(?P<y2>-?[\d.]+)'\s+id='c(?P<id>[\w-]+)'/>", svg):
        conns.append({"kind": "line", "id": m.group("id"),
                      "x1": float(m.group("x1")), "y1": float(m.group("y1")),
                      "x2": float(m.group("x2")), "y2": float(m.group("y2")),
                      "black": bool(m.group("cls1"))})
    print("connections:", len(conns))

    # ---- nodes --------------------------------------------------------------
    node_re = re.compile(
        r'<image class="circle-image" x="(?P<ix>-?[\d.]+)" y="(?P<iy>-?[\d.]+)" '
        r'width="(?P<iw>\d+)" height="(?P<ih>\d+)" xlink:href="(?P<icon>[^"]+)" />\s*'
        r'<a xlink:href="(?P<slug>[^"]*)"><use x="(?P<ux>-?[\d.]+)" y="(?P<uy>-?[\d.]+)" '
        r'id="n(?P<nid>\d+)" data-hover="(?P<hover>[^"]+)" xlink:href="#(?P<frame>\w+)"/></a>')
    raw = list(node_re.finditer(svg))
    if not raw:
        sys.exit("node regex matched nothing -- poe2db markup changed")
    print("nodes:", len(raw))

    # frame sizes come from the <defs> block
    frame_size = {m.group(1): (int(m.group(2)), int(m.group(3))) for m in re.finditer(
        r'<image id="(\w+)" width="(\d+)" height="(\d+)"', svg)}

    icon_map = {}
    nodes = []
    for i, m in enumerate(raw, 1):
        g = m.groupdict()
        icon_url = g["icon"]
        leaf = icon_url.rsplit("/", 1)[-1]
        local_icon = "assets/icons/" + leaf
        icon_map[leaf] = local_icon
        if download(icon_url, os.path.join(ASSETS, "icons", leaf), referer=page_url):
            print("  icon", leaf)

        hover_url = abs_hover(g["hover"], args.lang)
        tip = fetch(hover_url, referer=page_url)
        time.sleep(0.15)

        name_m = re.search(r'class="itemName typeLine">\s*<span class="lc">([^<]+)</span>', tip)
        name = (name_m.group(1) if name_m else g["slug"].rstrip("#").replace("_", " ")).strip()
        mods_html = re.findall(MOD_RE, tip, re.S)

        fw, fh = frame_size.get(g["frame"], (150, 150))
        kind = "notable" if ("notable" in g["frame"] or "keystone" in g["frame"]) else "basic"
        nodes.append({
            "order": i,
            "id": g["nid"],
            "slug": g["slug"].rstrip("#"),
            "name": name,
            "kind": kind,
            "frame": g["frame"],
            "frame_w": fw, "frame_h": fh,
            "icon": local_icon,
            "icon_x": float(g["ix"]), "icon_y": float(g["iy"]),
            "icon_w": int(g["iw"]), "icon_h": int(g["ih"]),
            "x": float(g["ux"]), "y": float(g["uy"]),
            "cx": float(g["ux"]) + fw / 2.0, "cy": float(g["uy"]) + fh / 2.0,
            "mods": [text_of(h) for h in mods_html],
            "mods_html": [clean_tooltip(h, icon_map) for h in mods_html],
            "tooltip_html": clean_tooltip(tip, icon_map),
            "source_hover": hover_url,
        })
        print("  %2d. %-26s %s" % (i, name, kind))

    # ---- shared UI chrome + fonts ------------------------------------------
    for local, url in UI_ASSETS.items():
        try:
            if download(url, os.path.join(ASSETS, "ui", local), referer=page_url):
                print("  ui", local)
        except Exception as e:
            print("  !! ui", local, e)
    for local, url in FONTS.items():
        try:
            if download(url, os.path.join(ASSETS, "fonts", local), referer="https://poe2db.tw/"):
                print("  font", local)
        except Exception as e:
            print("  !! font", local, e)

    os.makedirs(DATA, exist_ok=True)
    out = {
        "ascendancy": args.ascendancy,
        "source": page_url,
        "scraped_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "viewbox": viewbox,
        "background": "assets/tree/" + bg_name,
        "background_box": bg_box,
        "connections": conns,
        "nodes": nodes,
    }
    path = os.path.join(DATA, "nodes.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print("wrote", path, "(%d nodes, %d connections)" % (len(nodes), len(conns)))


if __name__ == "__main__":
    main()
