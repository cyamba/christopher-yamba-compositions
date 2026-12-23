#!/usr/bin/env python3
# Copyright (c) 2026 Christopher Yamba. All rights reserved. See LICENSE.
"""Check the records in works/ and rebuild COMPOSITIONS.md, STIM.md and catalog.json from them.

    python3 tools/build.py          rebuild
    python3 tools/build.py --check  only check, and fail if a built file is out of date
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/cyamba/christopher-yamba-compositions"
KEYS = ["title", "year", "instruments", "kind", "year_basis", "written_at", "set", "duration", "bars", "listen", "score", "page",
        "stim", "stim_title", "stim_id", "iswc", "checked"]
NEEDED = ["title", "year", "instruments", "kind", "year_basis", "stim", "checked"]
TBA = "To be added"


def read(path):
    m = re.fullmatch(r"---\n(.*?)\n---\n\n(.+)", path.read_text(), re.S)
    assert m, f"{path.name}: needs a block between --- lines, an empty line and a text"
    data = dict(line.split(":", 1) for line in m[1].splitlines())
    data = {k: v.strip() for k, v in data.items()}
    assert list(data) == KEYS, f"{path.name}: fields must be {KEYS}"
    for k in NEEDED:
        assert data[k], f"{path.name}: {k} is empty"
    for k in ("listen", "score", "page"):
        assert not data[k] or data[k].startswith("https://"), f"{path.name}: {k} must be a https link"
    assert data["checked"] in ("yes", "no"), f"{path.name}: checked must be yes or no"
    assert not re.search("[\u2013\u2014]", path.read_text()), f"{path.name}: long dash"
    return {**data, "id": path.stem, "text": m[2].strip()}


def when(w):
    m = re.search(r"\d{4}", w["year"])
    return (int(m[0]) if m else 9999, w["set"] or "~", w["title"])


def link(text, url):
    return f"[{text}]({url})" if url else ""


def compositions(works):
    out = ["# Compositions by Christopher Yamba", "",
           "All music © Christopher Yamba. All rights reserved. This page is built from the files in [works/](works/), oldest first.",
           "**To be added** means that I have not written it down yet. **Checked by me: not yet** means that the page was written from my old papers and published texts with help from an AI assistant, and I have not gone through it yet.", "",
           "| Year | Title | For | Listen | Score |", "|---|---|---|---|---|"]
    out += [f"| {w['year']} | [{w['title']}](#{w['id']}) | {w['instruments']} | {link('YouTube', w['listen'])} | {link('MuseScore', w['score'])} |" for w in works]
    for w in works:
        rows = [("Year", w["year"]), ("Year is based on", w["year_basis"]), ("For", w["instruments"]), ("Kind", w["kind"]), ("Part of", w["set"]),
                ("Written at", w["written_at"] or TBA), ("Length", w["duration"]), ("Bars", w["bars"]), ("Listen", link("YouTube", w["listen"])),
                ("Score", link("MuseScore", w["score"])), ("Read more", link("christopheryamba.com", w["page"])), ("STIM", stim(w)),
                ("Checked by me", "yes" if w["checked"] == "yes" else "not yet")]
        text = re.sub(r"\]\((?!https?:|#)([^)]+)\.md\)", r"](#\1)", re.sub(r"^#", "##", w["text"], flags=re.M))
        out += ["", f'<a id="{w["id"]}"></a>', "", f"## {w['title']}", "", "| | |", "|---|---|"]
        out += [f"| {k} | {v} |" for k, v in rows if v] + ["", text]
    return "\n".join(out) + "\n"


def stim(w):
    bits = [w["stim"][0].upper() + w["stim"][1:]]
    if w["stim_title"]:
        bits.append(f'title {w["stim_title"]}')
    if w["stim_id"]:
        bits.append(f'work number {w["stim_id"]}')
    if w["iswc"]:
        bits.append(f'ISWC {w["iswc"]}')
    return ", ".join(bits)


def stim_page(works):
    out = ["# STIM", "",
           "[STIM](https://www.stim.se/en) is the Swedish society that looks after the rights of composers. I am a member.", "",
           "The goal is one record here for each work registered at STIM. The rules:", "",
           "- **One composition, one row.** Recordings and arrangements stand inside their composition and have no row of their own.",
           "- **Music made by an AI model is not registered**, and is not in this catalogue.",
           "- STIM has more of my works than this list has yet. The two will be matched, and missing works added, when I sync them.",
           "- An empty number means that it has not been copied from STIM yet. It is never guessed.", "",
           "| Composition | Year | Status | Title at STIM | Work number | ISWC |", "|---|---|---|---|---|---|"]
    out += [f"| [{w['title']}](works/{w['id']}.md) | {w['year']} | {w['stim']} | {w['stim_title']} | {w['stim_id']} | {w['iswc']} |" for w in works]
    return "\n".join(out) + "\n"


def catalog(works):
    me = {"@type": "Person", "name": "Christopher Yamba", "url": "https://www.christopheryamba.com/",
          "sameAs": ["https://www.youtube.com/@ChristopherYamba", "https://www.youtube.com/@VoodooMan625", "https://musescore.com/user/37966796",
                     "https://github.com/cyamba"]}
    items = []
    for w in works:
        d = {"@type": "MusicComposition", "@id": f"{REPO}/blob/main/works/{w['id']}.md", "name": w["title"], "composer": {"@type": "Person", "name": "Christopher Yamba"},
             "copyrightHolder": {"@type": "Person", "name": "Christopher Yamba"}, "description": f"For {w['instruments']}", "creditText": "© Christopher Yamba. All rights reserved."}
        if re.fullmatch(r"\d{4}", w["year"]):
            d["dateCreated"] = w["year"]
        if w["iswc"]:
            d["iswcCode"] = w["iswc"]
        if w["set"]:
            d["isPartOf"] = {"@type": "CreativeWork", "name": w["set"].split(",")[0]}
        if w["listen"]:
            d["recordedAs"] = {"@type": "MusicRecording", "name": w["title"], "url": w["listen"]}
        same = [x for x in (w["score"], w["page"]) if x]
        if same:
            d["subjectOf"] = same
        items.append(d)
    return json.dumps({"@context": "https://schema.org", "@type": "Collection", "name": "Compositions by Christopher Yamba", "url": REPO, "creator": me,
                       "license": f"{REPO}/blob/main/LICENSE", "hasPart": items}, ensure_ascii=False, indent=1) + "\n"


def links():
    """Every relative link in the Markdown files must lead to a file here."""
    for f in [p for p in ROOT.rglob("*.md") if ".git/" not in str(p)]:
        for target in re.findall(r"\]\((?!https?:|mailto:|#)([^)#]+)", f.read_text()):
            assert (f.parent / target).exists(), f"{f.relative_to(ROOT)}: no such file: {target}"


works = sorted(map(read, (ROOT / "works").glob("*.md")), key=when)
stale = []
for name, text in {"COMPOSITIONS.md": compositions(works), "STIM.md": stim_page(works), "catalog.json": catalog(works)}.items():
    path = ROOT / name
    if "--check" in sys.argv:
        stale += [name] if not path.exists() or path.read_text() != text else []
    else:
        path.write_text(text)
assert not stale, f"out of date, run tools/build.py: {stale}"
links()
print(f"{len(works)} compositions, {sum(bool(w['listen']) for w in works)} to listen to, all checks passed")
