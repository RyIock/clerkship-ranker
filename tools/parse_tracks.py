"""Read the draft track schedule PDF into data/tracks.json.

Usage (from the repo root):
  python tools/parse_tracks.py "path/to/Draft 27-28 Track Schedule.pdf"

Needs pymupdf. The PDF is a grid: one row per track, grouped by site, with
twelve 4-week blocks plus a 1-week HSS2 column and a 2-week vacation column.
"""
import collections
import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent

# x centre (pt) of each column on the landscape letter page
CENT = [125, 177, 212, 256, 304, 346, 393, 446, 500, 540, 578, 626, 668, 715]
GAPS = {2, 9}  # HSS2 and vacation columns: text there is spill-over from the cell to its left
BLOCKS = [0, 1, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13]
BOUNDS = [(a + b) / 2 for a, b in zip(CENT, CENT[1:])]

# section label in the PDF -> schedule key
SECTIONS = {
    "Rowan Virtua": "rowanvirtua", "Trinity Mid Atlantic North": "trinitynorth",
    "Trinity Mid Atlantic South": "trinitysouth", "Holy Name": "holyname",
    "Atlanticare": "atlanticare", "Hudson": "hudson", "Capital": "capital",
    "Inspira": "inspira", "Atlantic Health": "atlantic", "Ocean": "ocean",
    "S. Ocean": "southernocean", "Tidal": "tidal", "Delaware": "delaware",
}
FIX = {"elective": "*Elective", "Psych - Ocean": "Psychiatry - Ocean", "Geri - Hudson": "Geriatrics - Hudson",
       "Pediatrics - Southern Jersey FMC": "Pediatrics - SJ FMC"}


def col(x):
    for i, b in enumerate(BOUNDS):
        if x < b:
            return i
    return len(BOUNDS)


def rows(doc):
    for pi, page in enumerate(doc):
        words = [w for w in page.get_text("words") if w[1] > (66 if pi == 0 else 50) and w[4] != "DRAFT"]
        lines = []
        for w in sorted(words, key=lambda w: (w[1] + w[3]) / 2):
            y = (w[1] + w[3]) / 2
            if lines and y - lines[-1][0] < 1.5:
                lines[-1][1].append(w)
            else:
                lines.append([y, [w]])
        for _, ws in lines:
            ws.sort(key=lambda w: w[0])
            label = " ".join(w[4] for w in ws if w[2] < 105)
            cells = collections.defaultdict(list)
            for w in ws:
                if (w[0] + w[2]) / 2 > 103:
                    cells[col((w[0] + w[2]) / 2)].append(w[4])
            r = [" ".join(cells.get(c, [])) for c in range(len(CENT))]
            for g in GAPS:  # long names overflow into the empty column to their right
                if r[g]:
                    r[g - 1] = (r[g - 1] + " " + r[g]).strip()
                    r[g] = ""
            yield label, [FIX.get(r[i], r[i]) for i in BLOCKS]


def main(pdf):
    doc = pymupdf.open(pdf)
    groups, sec = {}, None
    for label, blocks in rows(doc):
        m = re.match(r"(.+?) \((\d+)\)$", label)
        if m:
            sec = SECTIONS[m.group(1)]
            groups[sec] = {"label": label, "seats": int(m.group(2)), "tracks": []}
        groups[sec]["tracks"].append({"travel": label == "Schedules with Travel", "b": blocks})
    for k, g in groups.items():
        assert len(g["tracks"]) == g["seats"], (k, len(g["tracks"]), g["seats"])
        assert all(all(b) for t in g["tracks"] for b in t["b"]), k
    out = {
        "source": "Draft 27-28 Track Schedule (Rowan-Virtua SOM, DRAFT)",
        "blocks": ["5/3–5/30", "5/31–6/27", "7/5–8/1", "8/2–8/29", "8/30–9/26", "9/27–10/24",
                   "10/25–11/21", "11/22–12/19", "1/3–1/30", "1/31–2/27", "2/28–3/26", "3/27–4/23"],
        "breaks": {"after_block_2": "HSS2 · 6/28–7/4/27", "after_block_8": "Vacation · 12/20/27–1/2/28"},
        "groups": groups,
    }
    (ROOT / "data" / "tracks.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: len(g["tracks"]) for k, g in groups.items()})


if __name__ == "__main__":
    main(sys.argv[1])
