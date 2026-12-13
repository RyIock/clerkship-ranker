# Clerkship site ranker

A one-page tool for ranking Rowan-Virtua SOM third-year clerkship hospital sites (Class of 2029).
You pick the better of two site cards at a time, and a binary insertion sort builds the full rank
list in at most 45 picks for 15 sites. Each card shows rotations, electives, residencies, links and
a map of where you'd go, and holds your own pros and cons (saved in your browser).

Open `index.html` in a browser, or serve the repo with GitHub Pages. The page is self-contained.

## Editing

`index.html` is generated. Don't edit it by hand. Edit these instead:

| File | What it holds |
|---|---|
| `src/template.html` | Page layout, styles and app logic |
| `data/sites.json` | Every site: rotations, electives, residencies, quotes, links, photo |
| `data/places.json` | Hospital coordinates (from OpenStreetMap) and each site's map pins, with the rotations done at each pin |
| `data/images/` | Site photos |
| `data/geo/` | State outlines for the maps (US Census-derived GeoJSON) |
| `data/tracks.json` | Draft 2027–28 track schedules, one row of 12 blocks per track, grouped by site. Regenerate from the PDF with `python tools/parse_tracks.py "Draft 27-28 Track Schedule.pdf"` (needs pymupdf) |

Then rebuild:

```
pip install -r requirements.txt
python tools/build.py
```

Site details come from the Rowan-Virtua SOM Class of 2029 Hospital Request Process Prezi (Dec 2026).
Confirm anything important with Clinical Education.


https://ryiock.github.io/clerkship-ranker/#compare
