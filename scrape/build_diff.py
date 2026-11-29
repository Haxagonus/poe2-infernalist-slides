#!/usr/bin/env python3
"""Turn data/versions/*.json into data/changes.json -- the thing the slides read.

Produces, for every consecutive pair of captures:
  * which nodes were renamed, retuned, reworked, added or removed
  * the exact old/new mod lines

Mods are compared as a multiset so that poe2db merely reordering the lines on a
node (which it does) is reported as "reordered" and never as a balance change.

Usage:  python build_diff.py
"""
import glob
import json
import os
import re
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
VERSIONS = os.path.join(DATA, "versions")

NUM = re.compile(r'-?\d+(?:\.\d+)?')


def load_versions():
    files = [f for f in sorted(glob.glob(os.path.join(VERSIONS, "*.json")))
             if os.path.basename(f) not in ("index.json", "current.json")]
    files.append(os.path.join(VERSIONS, "current.json"))
    out = []
    for f in files:
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        d["_file"] = "data/versions/" + os.path.basename(f)
        out.append(d)
    out.sort(key=lambda d: d["date"])
    return out


def skeleton(mod):
    """Mod text with every number blanked -- same wording, different values?"""
    return NUM.sub("#", mod)


def classify(old_mods, new_mods):
    """numbers | wording | rework | reordered, given two mod lists."""
    if Counter(old_mods) == Counter(new_mods):
        return "reordered" if old_mods != new_mods else "same"
    old_sk, new_sk = Counter(map(skeleton, old_mods)), Counter(map(skeleton, new_mods))
    if old_sk == new_sk:
        return "numbers"
    # some shared wording survived -> a tweak; nothing shared -> a rework
    if set(old_sk) & set(new_sk):
        return "wording"
    return "rework"


def diff_pair(a, b):
    an = {n["id"]: n for n in a["nodes"]}
    bn = {n["id"]: n for n in b["nodes"]}
    changes = []
    for nid in sorted(set(an) | set(bn), key=lambda i: int(i)):
        x, y = an.get(nid), bn.get(nid)
        if x is None:
            changes.append({"id": nid, "name": y["name"], "kind": y["kind"],
                            "type": "added", "old_mods": [], "new_mods": y["mods"]})
            continue
        if y is None:
            changes.append({"id": nid, "name": x["name"], "kind": x["kind"],
                            "type": "removed", "old_mods": x["mods"], "new_mods": []})
            continue
        kind = classify(x["mods"], y["mods"])
        renamed = x["name"] != y["name"]
        if kind in ("same", "reordered") and not renamed:
            continue
        ctype = "renamed" if (renamed and kind in ("same", "reordered")) else kind
        if renamed and kind not in ("same", "reordered"):
            ctype = "renamed+" + kind
        changes.append({
            "id": nid,
            "name": y["name"],
            "old_name": x["name"],
            "new_name": y["name"],
            "renamed": renamed,
            "kind": y["kind"],
            "type": ctype,
            "icon_file": y.get("icon_file"),
            "old_mods": x["mods"],
            "new_mods": y["mods"],
        })
    # notables first, then by name
    changes.sort(key=lambda c: (c["kind"] != "notable", c["name"]))
    return changes


def main():
    versions = load_versions()
    print("versions:", len(versions))

    transitions = []
    for i in range(1, len(versions)):
        a, b = versions[i - 1], versions[i]
        ch = diff_pair(a, b)
        transitions.append({
            "from": a["date"], "to": b["date"],
            "from_file": a["_file"], "to_file": b["_file"],
            "change_count": len(ch),
            "changes": ch,
        })
        print("  %s -> %s : %d change(s)%s" % (
            a["date"], b["date"], len(ch),
            "   <-- " + ", ".join(c["name"] for c in ch) if ch else ""))

    # per-node timeline: only the captures where that node actually moved
    history = {}
    for n in versions[-1]["nodes"]:
        history[n["id"]] = {"id": n["id"], "name": n["name"], "kind": n["kind"],
                            "icon_file": n.get("icon_file"), "timeline": []}
    for v in versions:
        for n in v["nodes"]:
            h = history.setdefault(n["id"], {"id": n["id"], "name": n["name"],
                                             "kind": n["kind"],
                                             "icon_file": n.get("icon_file"),
                                             "timeline": []})
            tl = h["timeline"]
            if not tl or tl[-1]["name"] != n["name"] or Counter(tl[-1]["mods"]) != Counter(n["mods"]):
                tl.append({"date": v["date"], "name": n["name"], "mods": n["mods"]})

    out = {
        "ascendancy": versions[-1].get("label") and "Infernalist" or "Infernalist",
        "versions": [{"date": v["date"], "file": v["_file"],
                      "node_count": v["node_count"], "source": v.get("source")}
                     for v in versions],
        "transitions": transitions,
        "history": history,
    }
    path = os.path.join(DATA, "changes.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    total = sum(t["change_count"] for t in transitions)
    print("wrote %s (%d transitions, %d changes)" % (path, len(transitions), total))


if __name__ == "__main__":
    main()
