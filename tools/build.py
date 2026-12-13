"""Build index.html from src/template.html + data/ (sites, places, photos, state outlines).

Usage (from the repo root):
  python tools/build.py
"""
import base64
import io
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
data_dir = ROOT / "data"
D = json.loads((data_dir / "sites.json").read_text(encoding="utf-8"))
KEYS = ["id", "name", "region", "location", "students", "matrix", "highlights", "warning", "general",
        "rotations", "rotation_notes", "electives", "return_to_rowan", "residencies", "fellowships",
        "no_residency_note", "quotes", "links", "students_label"]


# ---------- map geometry ----------
import math
LAT0, LON0, K = 41.6, -76.6, 200.0          # top-left of the projected region, px per degree
COSL = math.cos(math.radians(39.7))
def proj(lat, lon):
    return round((lon - LON0) * COSL * K, 1), round((LAT0 - lat) * K, 1)

def rdp(pts, eps):
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1e-12
    dmax, idx = 0, 0
    for i in range(1, len(pts) - 1):
        d = abs(dy * pts[i][0] - dx * pts[i][1] + x2 * y1 - y2 * x1) / L
        if d > dmax:
            dmax, idx = d, i
    if dmax > eps:
        return rdp(pts[:idx + 1], eps)[:-1] + rdp(pts[idx:], eps)
    return [pts[0], pts[-1]]

def state_path(fname):
    d = json.loads((data_dir / "geo" / fname).read_text(encoding="utf-8"))
    f = d["features"][0] if d.get("type") == "FeatureCollection" else d
    g = f["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    out = []
    for poly in polys:
        for ring in poly:
            ring = [(lon, lat) for lon, lat in ring if -77.5 < lon < -72.5 and 37.0 < lat < 42.5] or []
            if len(ring) < 4:
                continue
            h = len(ring) // 2  # closed rings: simplify each half so the endpoints differ
            ring = rdp(ring[:h + 1], 0.003)[:-1] + rdp(ring[h:], 0.003)
            if len(ring) < 4:
                continue
            xy = [proj(lat, lon) for lon, lat in ring]
            out.append("M" + "L".join(f"{x},{y}" for x, y in xy) + "Z")
    return "".join(out)

STATES = {"NJ": "newjersey.geojson", "PA": "pennsylvania.geojson", "DE": "delaware.geojson",
          "MD": "maryland.geojson", "NY": "newyork.geojson"}
LABELS = {"NJ": (40.02, -74.48), "PA": (40.55, -75.55), "DE": (38.95, -75.48), "MD": (38.95, -76.62), "NY": (41.35, -74.35)}
P = json.loads((data_dir / "places.json").read_text(encoding="utf-8"))
GEO = {"states": {k: state_path(v) for k, v in STATES.items()},
       "labels": {k: proj(*v) for k, v in LABELS.items()},
       "towns": [[n, *proj(la, lo)] for n, la, lo in P["towns"]]}
RLAT, RLON = P["places"]["rowan"][1:]
def miles(lat, lon):
    a = math.sin(math.radians(lat - RLAT) / 2) ** 2 + math.cos(math.radians(lat)) * math.cos(math.radians(RLAT)) * math.sin(math.radians(lon - RLON) / 2) ** 2
    return round(3958.8 * 2 * math.asin(math.sqrt(a)))

sites = []
for s in D["sites"]:
    o = {k: s[k] for k in KEYS if k in s}
    o["short"] = s.get("short", s["name"])
    im = Image.open(data_dir / "images" / s["photo"]).convert("RGB")
    if s.get("photo_crop"):  # fraction of height to keep from the top (drops caption bands)
        im = im.crop((0, 0, im.width, int(im.height * s["photo_crop"])))
    im.thumbnail((720, 720))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=68, optimize=True, progressive=True)
    o["photo"] = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    o["pins"] = []
    for pid, role, note, cs in P["pins"].get(s["id"], []):
        name, la, lo = P["places"][pid]
        x, y = proj(la, lo)
        o["pins"].append({"n": name, "x": x, "y": y, "r": role, "t": note, "mi": miles(la, lo) if pid != "rowan" else None, "c": cs})
    if s["id"] in P.get("pin_notes", {}):
        o["pin_note"] = P["pin_notes"][s["id"]]
    sites.append(o)

js = json.dumps(sites, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
tpl = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
assert tpl.count("/*SITES*/[]") == 1
out = tpl.replace("/*SITES*/[]", js)
assert out.count("/*GEO*/{}") == 1
out = out.replace("/*GEO*/{}", json.dumps(GEO, separators=(",", ":")))
# draft track schedules, with repeated cell text stored once
T = json.loads((data_dir / "tracks.json").read_text(encoding="utf-8"))
strings, idx = [], {}
def sid(v):
    if v not in idx:
        idx[v] = len(strings); strings.append(v)
    return idx[v]
TR = {"blocks": T["blocks"], "breaks": list(T["breaks"].values()), "strings": strings,
      "groups": {k: {"t": [[1 if t["travel"] else 0, [sid(v) for v in t["b"]]] for t in g["tracks"]]} for k, g in T["groups"].items()}}
assert out.count("/*TRACKS*/{}") == 1
out = out.replace("/*TRACKS*/{}", json.dumps(TR, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))
(ROOT / "index.html").write_text(out, encoding="utf-8")
print(f"index.html {len(out.encode())/1024:.0f} KB, {len(sites)} sites")
