"""Shared helpers for reading layout.json (the single source of truth)."""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# LAYOUT_JSON (set by build_all.py --layout) selects an alternative layout, e.g. an option file.
LAYOUT = os.path.join(ROOT, os.environ.get("LAYOUT_JSON", "layout.json"))


def load(path=LAYOUT):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def fi(v):
    """inches -> feet-inches label, e.g. 13.5 -> 1'-1½\""""
    v = round(v * 2) / 2
    ft = int(v // 12); rem = v - ft * 12; whole = int(rem + 1e-9)
    s = f"{ft}'-{whole}"
    if abs(rem - whole - 0.5) < 1e-6:
        s += "½"
    return s + '"'


def thick(t):
    """wall thickness label: 9 -> 9\", 4.5 -> 4½\""""
    whole = int(t)
    return f"{whole}{'½' if abs(t - whole - 0.5) < 1e-6 else ''}\""


def walls_by_id(L):
    return {w["id"]: w for w in L["walls"]}


def wall_thickness(w):
    x1, y1, x2, y2 = w["rect"]
    return (y2 - y1) if w["axis"] == "x" else (x2 - x1)


def wall_extent(w):
    """(start, end) along the wall's axis."""
    x1, y1, x2, y2 = w["rect"]
    return (x1, x2) if w["axis"] == "x" else (y1, y2)


def wall_openings(L, wall_id):
    return sorted((o for o in L["openings"] if o.get("wall") == wall_id), key=lambda o: o["span"][0])


def face_length(rw):
    x1, y1, x2, y2 = rw["face"]
    return abs(x2 - x1) + abs(y2 - y1)


def face_openings(L, rw):
    """Openings of the parent wall that fall on this room face."""
    x1, y1, x2, y2 = rw["face"]
    a, b = (min(x1, x2), max(x1, x2)) if y1 == y2 else (min(y1, y2), max(y1, y2))
    return [o for o in wall_openings(L, rw["wall"]) if o["span"][0] < b - 0.01 and o["span"][1] > a + 0.01]


def opening_size(o):
    if o["type"] == "opening":
        return f"{fi(o['width'])} opening"
    return f"{fi(o['span'][1] - o['span'][0])} × {fi(o['height'])}"
