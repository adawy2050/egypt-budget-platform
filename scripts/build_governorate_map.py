#!/usr/bin/env python3
"""Build real Egypt governorate SVG paths for the bubble map.

Source: Natural Earth 1:10m Admin-1 (ne_10m_admin_1_states_provinces),
public domain, https://www.naturalearthdata.com/ -- "Made with Natural Earth".
Download the GeoJSON once, then run:
  python3 scripts/build_governorate_map.py /path/to/ne_10m_admin_1_states_provinces.geojson
It rewrites the GOV_MAP block between markers in index.html and app/index.html.
Projection: equirectangular scaled by cos(27 deg), viewBox 940x800.
"""
import json, math, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME = {"North Sinai": "North Sinai", "Aswan": "Aswan", "Red Sea": "Red Sea",
        "Matrouh": "Matruh", "New Valley": "New Valley", "Suez": "Suez",
        "South Sinai": "South Sinai", "Port Said": "Port Said",
        "Dakahlia": "Dakahlia", "Al Sharqia": "Sharqia", "Ismailia": "Ismailia",
        "Damietta": "Damietta", "Kafr el-Sheikh": "Kafr ElSheikh",
        "Beheira": "Beheira", "Alexandria": "Alexandria", "Cairo": "Cairo",
        "Giza": "Giza", "Minya": "Minya", "Faiyum": "Fayoum",
        "Beni Suef": "Beni Suef", "Monufia": "Menoufia", "Qalyubia": "Qalyubia",
        "Gharbia": "Gharbia", "Sohag": "Sohag", "Qena": "Qena",
        "Asyut": "Asyut", "Luxor": "Luxor"}
ORDER = ["Matruh", "Alexandria", "Beheira", "Kafr ElSheikh", "Gharbia",
         "Menoufia", "Dakahlia", "Damietta", "Sharqia", "Qalyubia",
         "Port Said", "Ismailia", "Suez", "North Sinai", "South Sinai",
         "Cairo", "Giza", "Fayoum", "Beni Suef", "Minya", "Asyut",
         "Sohag", "Qena", "Luxor", "Aswan", "Red Sea", "New Valley"]
# label point overrides (lon, lat) where the polygon centroid sits in desert
LABEL_PT = {"Giza": (31.05, 29.95), "Cairo": (31.45, 30.05),
            "Matruh": (26.6, 30.3), "New Valley": (28.3, 25.6),
            "Red Sea": (34.2, 25.4), "North Sinai": (33.7, 30.35),
            "South Sinai": (33.85, 28.9), "Minya": (30.75, 28.35),
            "Asyut": (31.15, 27.25), "Sohag": (31.85, 26.55),
            "Qena": (32.55, 26.2), "Luxor": (32.65, 25.7),
            "Aswan": (32.75, 23.6), "Beni Suef": (31.05, 28.95),
            "Fayoum": (30.75, 29.3), "Suez": (32.55, 29.85)}
# label offsets in px (dx, dy, anchor) to un-crowd the Delta / Canal cities
LABEL_OFF = {"Alexandria": (-18, -20, "end"), "Beheira": (-20, 6, "end"),
             "Kafr ElSheikh": (-10, -24, "end"), "Gharbia": (-22, -8, "end"),
             "Menoufia": (-22, 14, "end"), "Dakahlia": (42, -8, "start"),
             "Damietta": (46, -30, "start"), "Sharqia": (48, -6, "start"),
             "Qalyubia": (-16, -20, "end"), "Port Said": (58, -26, "start"),
             "Ismailia": (28, 18, "start"), "Cairo": (0, 0, "middle"),
             "Giza": (-20, 18, "end"), "Fayoum": (-14, 14, "end"),
             "Beni Suef": (18, 16, "start"),
             "North Sinai": (30, -20, "start"),
             "Suez": (30, 34, "start")}

W, H = 940, 800
LON0, LON1, LAT0, LAT1 = 24.35, 37.15, 21.75, 31.85
KX = math.cos(math.radians(27))
SCALE = min((W - 36) / ((LON1 - LON0) * KX), (H - 56) / (LAT1 - LAT0))
OX = (W - (LON1 - LON0) * KX * SCALE) / 2
OY = 34

def proj(lon, lat):
    return (OX + (lon - LON0) * KX * SCALE, OY + (LAT1 - lat) * SCALE)

def rings(geom):
    if geom["type"] == "Polygon":
        return geom["coordinates"]
    return [r for poly in geom["coordinates"] for r in poly]

def simplify(pts, tol=0.006):
    """Douglas-Peucker on an open chain (degrees)."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = pts[a]; bx, by = pts[b]
        dx, dy = bx - ax, by - ay
        norm = math.hypot(dx, dy) or 1e-9
        worst, wi = tol, -1
        for i in range(a + 1, b):
            px, py = pts[i]
            dist = abs(dy * px - dx * py + bx * ay - by * ax) / norm
            if dist > worst:
                worst, wi = dist, i
        if wi > 0:
            keep[wi] = True; stack += [(a, wi), (wi, b)]
    return [p for p, k in zip(pts, keep) if k]

def centroid(ring):
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        f = x1 * y2 - x2 * y1; a += f; cx += (x1 + x2) * f; cy += (y1 + y2) * f
    if abs(a) < 1e-12:
        return ring[0]
    return (cx / (3 * a), cy / (3 * a))

def main():
    src = pathlib.Path(sys.argv[1])
    data = json.loads(src.read_text(encoding="utf-8"))
    feats = {}
    for f in data["features"]:
        p = f["properties"]
        if p.get("adm0_a3") == "EGY" and p.get("name_en") in NAME:
            feats[NAME[p["name_en"]]] = f
    assert sorted(feats) == sorted(ORDER), (sorted(feats), sorted(ORDER))
    out = {}
    for name in ORDER:
        geom = feats[name]["geometry"]
        parts = []
        for ring in rings(geom):
            raw = [tuple(p[:2]) for p in ring]
            if len(raw) > 1 and raw[0] == raw[-1]:
                raw = raw[:-1]  # closed ring
            if len(raw) > 3:
                # split ring at farthest point so DP gets distinct endpoints
                far = max(range(len(raw)),
                          key=lambda i: (raw[i][0]-raw[0][0])**2 + (raw[i][1]-raw[0][1])**2)
                pts = simplify(raw[:far+1])[:-1] + simplify(raw[far:] + [raw[0]])[:-1]
            else:
                pts = raw
            if len(pts) < 3:
                continue
            xy = [proj(lon, lat) for lon, lat in pts]
            parts.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in xy) + "Z")
        if name in LABEL_PT:
            c = proj(*LABEL_PT[name])
        else:
            big = max(rings(geom), key=len)
            c = proj(*centroid(big))
        dx, dy, anchor = LABEL_OFF.get(name, (0, -4, "middle"))
        out[name] = {"d": "".join(parts),
                     "c": [round(c[0], 1), round(c[1], 1)],
                     "l": [dx, dy, anchor]}
    js = ("/* GOV_MAP_START: Natural Earth 1:10m Admin-1, public domain; "
          "regenerate with scripts/build_governorate_map.py */\n"
          "const GOV_MAP=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n"
          "/* GOV_MAP_END */")
    for rel in ("index.html", "app/index.html"):
        path = ROOT / rel
        html = path.read_text(encoding="utf-8")
        a = html.index("/* GOV_MAP_START"); b = html.index("/* GOV_MAP_END */") + len("/* GOV_MAP_END */")
        path.write_text(html[:a] + js + html[b:], encoding="utf-8")
        print(rel, "map bytes", len(js))
    print("governorates", len(out), "scale px/deg-lat", round(SCALE, 1))

if __name__ == "__main__":
    main()
