"""Render the 2BHK plan legend SVG from layout.json (companion to 2bhk_plan_layout.svg).
Walls, room walls and doors/windows tables are computed from the geometry; prose comes from layout.json "legend".
Usage: python scripts/gen_legend.py [out.svg]"""
import os, sys
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layoutlib import (ROOT, LAYOUT, load, fi, thick, walls_by_id, wall_thickness, wall_extent, wall_openings,
                       face_length, face_openings, opening_size, wall_length, size_in, shed_size, wall_parts)

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "2bhk_plan_legend.svg")
L = load()
S = L["styles"]
WB = walls_by_id(L)
W = 1000
X0 = 28
G = "#555"
ZEBRA = "#f3f1ec"

o = []
y = 0

def t(x, yy, s, size=13, weight="normal", fill="#222", italic=False):
    st = ' font-style="italic"' if italic else ""
    o.append(f'<text x="{x}" y="{yy}" font-size="{size}" font-weight="{weight}" fill="{fill}"{st}>{escape(s)}</text>')

def h2(s):
    global y
    y += 34
    t(X0, y, s, 19, "bold")
    y += 10

def header(cols, names):
    global y
    y += 16
    for c, s in zip(cols, names):
        t(c, y, s, 13, "bold")
    o.append(f'<line x1="{X0}" y1="{y+6}" x2="{W-X0}" y2="{y+6}" stroke="#bbb" stroke-width="0.8"/>')

def zebra(i, top, h):
    if i % 2 == 0:
        o.append(f'<rect x="{X0-6}" y="{top}" width="{W-2*X0+12}" height="{h}" fill="{ZEBRA}"/>')

def short(wid):
    return wid.replace("Wall ", "")

# ------------------------------------------------------------------ title + summary
y = 44
t(X0, y, L["meta"]["legend_title"], 22, "bold")
y += 8
def wrap(text, width):
    """split text into lines of at most `width` characters, at spaces"""
    lines, cur = [], ""
    for word in text.split(" "):
        if cur and len(cur) + 1 + len(word) > width:
            lines.append(cur); cur = word
        else:
            cur = f"{cur} {word}" if cur else word
    return lines + ([cur] if cur else [])

for k, v in L["legend"]["summary"]:
    y += 22
    t(X0, y, k, 13, "bold")
    for i, line in enumerate(wrap(v, 122)):
        if i:
            y += 17
        t(X0 + 128, y, line, 12.5)

# ------------------------------------------------------------------ staircase region: total area, shown on its own
REG = L.get("stair", {}).get("region")
if REG:
    area = sum((x2 - x1) * (y2 - y1) for x1, y1, x2, y2 in REG)
    bw = max(r[2] for r in REG) - min(r[0] for r in REG)
    bh = max(r[3] for r in REG) - min(r[1] for r in REG)
    def overlap(r):
        return sum(max(0, min(r[2], q[2]) - max(r[0], q[0])) * max(0, min(r[3], q[3]) - max(r[1], q[1])) for q in REG)
    parts, used_ = [], 0.0
    for rm in L["rooms"]:
        own = sum((r[2] - r[0]) * (r[3] - r[1]) for r in rm["rects"])
        ov = sum(overlap(r) for r in rm["rects"])
        if own and ov >= 0.95 * own:              # rooms that lie in the stair region
            used_ += ov; parts.append(f"{rm['name']} {ov / 144:.1f}")
    note = wrap(L["stair"].get("region_note", ""), 140)
    lines = 1 + len(note) + (1 if parts else 0)
    y += 30
    o.append(f'<rect x="{X0 - 6}" y="{y - 20}" width="{W - 2 * X0 + 12}" height="{14 + 18 * lines}" fill="#f6e7df" '
             f'stroke="#a9533f" stroke-width="1"/>')
    t(X0 + 4, y, f"Staircase region: {area / 144:.0f} sq ft", 16, "bold", "#a9533f")
    t(X0 + 250, y, f"{fi(bw)} (E-W) × {fi(bh)} (N-S) overall, {'L-shaped' if len(REG) > 1 else 'rectangular'}", 12.5, "bold")
    for line in note:
        y += 18; t(X0 + 4, y, line, 11.5)
    if parts:
        y += 18
        t(X0 + 4, y, "made up of: " + " · ".join(parts) + f" · walls {(area - used_) / 144:.1f} sq ft", 11.5, fill=G)
    y += 6

# ------------------------------------------------------------------ walls (structural)
h2("Walls (thickness × length)")
cols = [X0, X0 + 62, X0 + 200, X0 + 310]
header(cols, ["Wall", "Thickness × length", "Solid length", "Runs / separates · openings"])
for i, w in enumerate(L["walls"]):
    a, b = wall_extent(w)
    ops = wall_openings(L, w["id"])
    solid = (b - a) - sum(op["span"][1] - op["span"][0] for op in ops)
    opn = ", ".join(f"{op['id']} {fi(op['span'][1] - op['span'][0])}" for op in ops) or "no openings"
    pts = [a] + [v for op in ops for v in op["span"]] + [b]
    segs = [(pts[k], pts[k + 1]) for k in range(0, len(pts), 2) if pts[k + 1] - pts[k] > 0.01]
    nm = short(w["id"])
    pcs = (", ".join(f"{nm}-{n+1} {fi(s2 - s1)}" for n, (s1, s2) in enumerate(segs)) if ops
           else f"{nm} {fi(b - a)}")
    y += 24
    zebra(i, y - 16, 48)
    t(cols[0], y, w["id"], 13, "bold"); t(cols[1], y, f"{thick(wall_thickness(w))} × {fi(b - a)}", 13)
    t(cols[2], y, fi(solid), 13); t(cols[3], y, w["runs"], 13)
    t(cols[3], y + 15, opn, 11.5, fill=G)
    t(cols[3], y + 29, "pieces: " + pcs, 11.5, fill=G)
    y += 24
y += 22
for s in L["legend"]["wall_notes"]:
    t(X0, y, s, 12, fill=G, italic=True); y += 18

# ------------------------------------------------------------------ room walls
h2("Room walls (one name per wall: own thickness × own length)")
rc = [X0, X0 + 62, X0 + 128, X0 + 248, X0 + 600]
header(rc, ["Wall", "Part of", "Thickness × length", "Rooms on its two sides", "Openings"])
for i, rw in enumerate(L["room_walls"]):
    parts = wall_parts(L, rw)
    split = len(parts) > 1
    y += 21
    zebra(i, y - 15, 38 if split else 21)
    ops = face_openings(L, rw)
    a, b = rw.get("sides", [[rw["room"]], ["—"]])
    t(rc[0], y, rw["id"], 12.5, "bold", S.get("room_wall", "#6b4fa0"))
    t(rc[1], y, rw["wall"], 12.5)
    t(rc[2], y, f"{thick(wall_thickness(WB[rw['wall']]))} × {fi(wall_length(L, rw))}", 12.5)
    t(rc[3], y, f"{', '.join(a)}  |  {', '.join(b)}", 12.5)
    t(rc[4], y, ", ".join(opening_size(op) if op["type"] == "railing" else f"{op['id']} {opening_size(op)}"
                          for op in ops) or "—", 12.5)
    if split:                                     # the wall piece by piece, with the openings between
        y += 17
        t(rc[1], y, "pieces: " + "  ·  ".join(f"{p['name']} {fi(p['b'] - p['a'])}" if p["kind"] == "piece"
                                              else f"[{p['id'] if p['type'] != 'railing' else 'railing'} {fi(p['b'] - p['a'])}]"
                                              for p in parts), 11.5, fill=G)
y += 22
for s in L["legend"].get("room_wall_notes", []):
    t(X0, y, s, 12, fill=G, italic=True); y += 18

# ------------------------------------------------------------------ corner / junction pieces
h2("Corner and junction pieces (where walls meet)")
jc = [X0, X0 + 60, X0 + 190, X0 + 360]
header(jc, ["Piece", "Size (E-W × N-S)", "Walls meeting", "Corner of"])
for i, j in enumerate(L.get("junctions", [])):
    x1, y1, x2, y2 = j["rect"]
    y += 21
    zebra(i, y - 15, 21)
    t(jc[0], y, j["id"], 12.5, "bold", "#b07a12")
    t(jc[1], y, f"{size_in(x2 - x1)} × {size_in(y2 - y1)}", 12.5)
    t(jc[2], y, " + ".join(j["walls"]), 12.5)
    t(jc[3], y, ", ".join(j["rooms"]), 12.5)
y += 22
t(X0, y, "Each block is counted once; room-wall lengths above are clear faces and do not include these blocks.",
  12, fill=G, italic=True)
y += 18

# ------------------------------------------------------------------ sheds
TR = L.get("terrace", {})
SHEDS = TR.get("sheds", [])
if SHEDS:
    h2("Sheds (roof slab carried out past the outer walls)")
    sc = [X0, X0 + 70, X0 + 124, X0 + 180, X0 + 340, X0 + 424]
    header(sc, ["Shed", "Faces", "Along", "Projection × length", "Area", "Covers"])
    total = 0
    for i, sh in enumerate(SHEDS):
        depth, length = shed_size(L, sh)
        area = depth * length / 144
        total += area
        y += 21
        zebra(i, y - 15, 21)
        t(sc[0], y, sh["id"], 12.5, "bold", "#4a6378")
        t(sc[1], y, sh["faces"], 12.5)
        t(sc[2], y, short(sh["wall"]), 12.5)
        t(sc[3], y, f"{fi(depth)} × {fi(length)}", 12.5)
        t(sc[4], y, f"{area:.1f} sq ft", 12.5)
        t(sc[5], y, sh.get("note", ""), 12.5)
    z1, z2 = TR["slab"]["z"]
    y += 22
    t(X0, y, f"{thick(z2 - z1)} slab, underside +{fi(z1)}, top +{fi(z2)}, part of the terrace. Length includes the corners. "
             f"Total {total:.1f} sq ft.", 12, fill=G, italic=True)
    y += 18
    pts = TR.get("parapets", [])
    if pts:
        th = min(min(p["rect"][2] - p["rect"][0], p["rect"][3] - p["rect"][1]) for p in pts)
        hh = pts[0]["z"][1] - pts[0]["z"][0]
        t(X0, y, f"Terrace parapet {thick(th)} × {fi(hh)} high on the shed edges: " + ", ".join(p["id"] for p in pts) + ".",
          12, fill=G, italic=True)
        y += 18
        if TR.get("parapet_note"):
            t(X0, y, TR["parapet_note"], 12, fill=G, italic=True)
            y += 18
    mt = TR.get("mumty")
    if mt:
        rz = mt["roof"]["z"]
        door = f"; door {mt['walls'][0]['door']} onto the roof" if mt["walls"] and mt["walls"][0].get("door") else ""
        t(X0, y, f"Mumty ({mt['name']}): walls {', '.join(w['id'] for w in mt['walls'])} from +{fi(mt['z'][0])} to "
                 f"+{fi(mt['z'][1])}, roof slab {thick(rz[1] - rz[0])}{door}. {mt.get('note', '')}.", 12, fill=G, italic=True)
        y += 18
    ori = L["meta"].get("orientation")
    if ori:
        t(X0, y, ori["note"], 12, fill=G, italic=True)
        y += 18

# ------------------------------------------------------------------ doors & windows
h2("Doors and windows")
dc = [X0, X0 + 46, X0 + 112, X0 + 372, X0 + 490, X0 + 548]
header(dc, ["Tag", "Wall", "Room", "W × H", "Sill", "Position"])
for i, op in enumerate(L["openings"]):
    y += 21
    zebra(i, y - 15, 21)
    wall = op.get("walls") or short(op["wall"])
    sill = "—" if op["type"] in ("door", "opening") else fi(op["sill"])
    for j, (c, s) in enumerate(zip(dc, [op["id"], wall, op["room"], opening_size(op), sill, op["position"]])):
        t(c, y, s, 12.5, "bold" if j == 0 else "normal")

# ------------------------------------------------------------------ dimension key
h2("Dimensions")
key = [
    (S["dim"], "", "wall to wall (clear, face to face)"),
    (S["clear"], "4,3", "wall to furniture (clear)"),
    ("#333", "", "furniture sizes (each side of the L sofa)"),
    (S["dim"], "", "openings without a door (O1, O2)"),
    (S["chain"], "", "outside chains: long dimensions only (room clear sizes, overalls)"),
    (S["upper"], "4,3", "what is overhead (flight C, top landing, roofed end)"),
    (S["wall"], "", "overall dimensions"),
]
for col, da, s in key:
    y += 22
    dash = f' stroke-dasharray="{da}"' if da else ""
    o.append(f'<line x1="{X0}" y1="{y-4}" x2="{X0+52}" y2="{y-4}" stroke="{col}" stroke-width="1.6"{dash}/>')
    for xx in (X0, X0 + 52):
        o.append(f'<line x1="{xx-4}" y1="{y}" x2="{xx+4}" y2="{y-8}" stroke="{col}" stroke-width="1.4"/>')
    t(X0 + 66, y, s, 12.5)

# ------------------------------------------------------------------ symbols
h2("Symbols")
sym_y = y + 14
items = [("wall", "9\" outer / 4½\" inner wall"), ("win", "window (W)"), ("exh", "exhaust (E), dashed on Wall C"),
         ("door", "door swing (hinge at the pivot)"), ("dash", "upper level above (landings, flight C)"),
         ("rw", "room wall name · own thickness × own length (white, in the wall strip)"),
         ("jn", "corner / junction piece name and size (amber, in the block)"),
         ("wl", "window / exhaust tag · width × height (blue, in the window)"),
         ("shed", "shed overhead: roof slab projection (tinted, dashed outer edge)")]
for k, (kind, label) in enumerate(items):
    yy = sym_y + k * 26
    x = X0
    if kind == "wall":
        o.append(f'<rect x="{x}" y="{yy-8}" width="52" height="10" fill="{S["wall"]}"/>')
    elif kind == "win":
        o.append(f'<rect x="{x}" y="{yy-8}" width="52" height="10" fill="#fbfbfb" stroke="#555" stroke-width="0.8"/>')
        for f in (1 / 3, 2 / 3):
            o.append(f'<line x1="{x}" y1="{yy-8+10*f}" x2="{x+52}" y2="{yy-8+10*f}" stroke="#666" stroke-width="0.6"/>')
    elif kind == "exh":
        o.append(f'<rect x="{x}" y="{yy-8}" width="52" height="10" fill="#fbfbfb" stroke="#555" stroke-width="0.8" stroke-dasharray="3,2"/>')
    elif kind == "door":
        o.append(f'<line x1="{x}" y1="{yy+2}" x2="{x+20}" y2="{yy+2}" stroke="#333" stroke-width="1.4"/>')
        o.append(f'<path d="M{x},{yy-18} A20,20 0 0 1 {x+20},{yy+2}" fill="none" stroke="#777" stroke-width="0.8" stroke-dasharray="3,2"/>')
        o.append(f'<line x1="{x}" y1="{yy-18}" x2="{x}" y2="{yy+2}" stroke="#333" stroke-width="0.6"/>')
    elif kind == "dash":
        o.append(f'<rect x="{x}" y="{yy-8}" width="52" height="10" fill="none" stroke="#777" stroke-width="0.8" stroke-dasharray="4,2.5"/>')
    elif kind in ("rw", "jn"):
        o.append(f'<rect x="{x}" y="{yy-11}" width="52" height="14" fill="{S["wall"]}"/>')
        t(x + 4, yy, "MB-N" if kind == "rw" else "J1", 11, "bold", "#fff" if kind == "rw" else "#ffd88a")
    elif kind == "wl":
        o.append(f'<rect x="{x}" y="{yy-11}" width="52" height="14" fill="#fbfbfb" stroke="#555" stroke-width="0.8"/>')
        t(x + 4, yy, "W5", 11, "bold", "#1f5a85")
    elif kind == "shed":
        o.append(f'<rect x="{x}" y="{yy-11}" width="52" height="14" fill="#e3e9ee"/>')
        o.append(f'<path d="M{x},{yy-11} H{x+52} V{yy+3}" fill="none" stroke="#4a6378" stroke-width="0.9" '
                 f'stroke-dasharray="4,2"/>')
        t(x + 4, yy, "SH-NE", 10, "bold", "#4a6378")
    t(X0 + 66, yy, label, 12.5)
y = sym_y + len(items) * 26 - 10

# ------------------------------------------------------------------ assumptions
h2("Assumed (not on the source image)")
for s in L["legend"]["assumptions"]:
    y += 20
    t(X0, y, s, 12.5, fill=G, italic=True)

y += 30
t(X0, y, f"Generated from {os.path.basename(LAYOUT)} · companion to "
         f"{os.path.basename(os.environ.get('PLAN_SVG', '2bhk_plan_layout.svg'))} and "
         f"{os.environ.get('HTML_3D', 'house3d.html')}", 11, fill="#888")
H = y + 24

svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
       f'font-family="Helvetica, Arial, sans-serif">',
       '<title>2BHK plan legend</title>',
       f'<rect width="{W}" height="{H}" fill="{S["bg"]}"/>'] + o + ['</svg>']
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(svg))
print("wrote", OUT, W, "x", H)
