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
        "stim", "stim_title", "stim_id", "iswc", "stim_alt", "stim_artist", "checked"]
NEEDED = ["title", "year", "instruments", "kind", "year_basis", "stim", "checked"]
TBA = "To be added"
SYNCED = "1 January 2027"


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
    return (int(m[0]) if m else 9999, w["set"] or "~", w["title"].lower())


def bare(w):
    """Nothing is written about it yet, so it only stands in the tables."""
    return w["text"] == "The story of this piece is still to be written." and not w["listen"]


def link(text, url):
    return f"[{text}]({url})" if url else ""


def compositions(works):
    out = ["# Compositions by Christopher Yamba", "",
           "All music © Christopher Yamba. All rights reserved. I composed every work here myself. The orchestra versions from 2026 are orchestrated with Claude Code, an AI assistant. Julfuga 2 and the 2nd revision of Symphonietta I are also completed with Claude Code. The other works are made without AI. This page is built from the files in [works/](works/), oldest first, and then those whose year is not written down yet.",
           "**To be added** means that I have not written it down yet. **Checked by me: not yet** means that the page was written from my old papers and published texts with help from an AI assistant, and I have not gone through it yet.", "",
           "| Year | Title | For | Length | Listen | Score |", "|---|---|---|---|---|---|"]
    out += [f"| {w['year']} | [{w['title']}]({'works/' + w['id'] + '.md' if bare(w) else '#' + w['id']}) | {w['instruments']} | {w['duration']} "
            f"| {link('YouTube', w['listen'])} | {link('MuseScore', w['score'])} |" for w in works]
    for w in works:
        if bare(w):
            continue
        rows = [("Year", w["year"]), ("Year is based on", w["year_basis"]), ("For", w["instruments"]), ("Kind", w["kind"]), ("Part of", w["set"]),
                ("Written at", w["written_at"] or TBA), ("Length", w["duration"]), ("Bars", w["bars"]), ("Listen", link("YouTube", w["listen"])),
                ("Score", link("MuseScore", w["score"])), ("Read more", link("christopheryamba.com", w["page"])), ("STIM", stim(w)),
                ("Checked by me", "yes" if w["checked"] == "yes" else "not yet")]
        text = re.sub(r"\]\((?!https?:|#)([^)]+)\.md\)", r"](works/\1.md)", re.sub(r"^#", "##", w["text"], flags=re.M))
        out += ["", f'<a id="{w["id"]}"></a>', "", f"## {w['title']}", "", "| | |", "|---|---|"]
        out += [f"| {k} | {v} |" for k, v in rows if v] + ["", text]
    return "\n".join(out) + "\n"


def stim(w):
    if not w["stim_id"]:
        return w["stim"][0].upper() + w["stim"][1:]
    same = w["stim_title"].lower() == w["title"].lower()
    return ", ".join([f'Work number {w["stim_id"]}'] + [f'ISWC {w["iswc"]}'] * bool(w["iswc"]) + [f'title {w["stim_title"]}'] * (not same))


def stim_page(works):
    there = sorted((w for w in works if w["stim_id"]), key=lambda w: w["stim_title"])
    rest = [w for w in works if not w["stim_id"]]
    out = ["# STIM", "",
           "[STIM](https://www.stim.se/en) is the Swedish society that looks after the rights of composers. I am a member. This page matches my",
           f"works in STIM's register, as it was on {SYNCED}, one to one with this catalogue.", "",
           "- **One work at STIM, one file here.** Recordings and arrangements stand inside their composition.",
           "- **I composed all of it myself.** One work, *King: Jupiter*, is orchestrated with Claude Code, an AI assistant. The others are made without AI.",
           "- The **work number** is STIM's own. The **ISWC** is the international number of a composition, like the ISBN of a book. New works get theirs later.",
           "- Nothing is guessed. An empty field is empty at STIM too.", "",
           f"## Registered: {len(there)} works", "", "| Title at STIM | In this catalogue | Work number | ISWC | Alternative titles at STIM | Artist at STIM |", "|---|---|---|---|---|---|"]
    out += [f"| {w['stim_title']} | [{w['title']}](works/{w['id']}.md) | {w['stim_id']} | {w['iswc']} | {w['stim_alt']} | {w['stim_artist']} |" for w in there]
    out += ["", f"## Not registered yet: {len(rest)} works", "", "| Composition | Year | For |", "|---|---|---|"]
    out += [f"| [{w['title']}](works/{w['id']}.md) | {w['year']} | {w['instruments']} |" for w in rest]
    return "\n".join(out) + "\n"


def catalog(works):
    me = {"@type": "Person", "name": "Christopher Yamba", "url": "https://www.christopheryamba.com/",
          "sameAs": ["https://www.youtube.com/@ChristopherYamba", "https://www.youtube.com/@VoodooMan625", "https://musescore.com/user/37966796",
                     "https://github.com/cyamba"]}
    items = []
    for w in works:
        d = {"@type": "MusicComposition", "@id": f"{REPO}/blob/main/works/{w['id']}.md", "name": w["title"], "composer": {"@type": "Person", "name": "Christopher Yamba"},
             "copyrightHolder": {"@type": "Person", "name": "Christopher Yamba"}, "creditText": "© Christopher Yamba. All rights reserved."}
        if w["instruments"] != TBA:
            d["description"] = f"For {w['instruments']}"
        other = [x for x in w["stim_alt"].split(", ") if x]
        if other:
            d["alternateName"] = other
        if w["stim_id"]:
            d["identifier"] = {"@type": "PropertyValue", "propertyID": "STIM work number", "value": w["stim_id"]}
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


def numbers(works):
    for k in ("stim_id", "iswc"):
        seen = [w[k] for w in works if w[k]]
        assert len(seen) == len(set(seen)), f"the same {k} stands in two files"
    for w in works:
        assert not w["iswc"] or re.fullmatch(r"T-\d{3}\.\d{3}\.\d{3}-\d", w["iswc"]), f"{w['id']}: odd ISWC"


works = sorted(map(read, (ROOT / "works").glob("*.md")), key=when)
numbers(works)
stale = []
for name, text in {"COMPOSITIONS.md": compositions(works), "STIM.md": stim_page(works), "catalog.json": catalog(works)}.items():
    path = ROOT / name
    if "--check" in sys.argv:
        stale += [name] if not path.exists() or path.read_text() != text else []
    else:
        path.write_text(text)
assert not stale, f"out of date, run tools/build.py: {stale}"
links()
print(f"{len(works)} compositions, {sum(bool(w['stim_id']) for w in works)} at STIM, {sum(bool(w['listen']) for w in works)} to listen to, all checks passed")
