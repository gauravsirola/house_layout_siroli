"""Render the 2BHK floor plan SVG from layout.json.
Units: inches. Origin = outer NW corner of the house; x grows east, y grows south.
Usage: python scripts/gen_plan.py [out.svg]"""
import math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layoutlib import (ROOT, load, fi, thick, walls_by_id, wall_thickness, wall_extent, wall_openings, face_length,
                       opening_size, wall_length, size_in, shed_size, shed_outline, wall_parts)

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "2bhk_plan_layout.svg")
L = load()
S = L["styles"]
UPPER_C = S["upper"]

DIM_STYLES = {  # style -> (colour, dashed)
    "room": (S["dim"], False), "clear": (S["clear"], True), "furn": ("#333", False),
    "chain": (S["chain"], False), "overall": (S["wall"], False), "upper": (S["upper"], True),
}

o = []
def add(s): o.append(s)

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def rect(x1, y1, x2, y2, fill, stroke="none", sw=0.4, extra=""):
    add(f'<rect x="{x1}" y="{y1}" width="{round(x2-x1, 4)}" height="{round(y2-y1, 4)}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{sw}" {extra}/>')

def line(x1, y1, x2, y2, stroke, sw=0.35, extra=""):
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

def text(x, y, s, size=4, weight="normal", fill=S["text"], rot=0, anchor="middle"):
    tr = f' transform="rotate({rot} {x} {y})"' if rot else ""
    add(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
        f'text-anchor="{anchor}" dominant-baseline="middle"{tr}>{esc(s)}</text>')

def T(t):
    x, y = t["at"]
    text(x, y, t["t"], t.get("size", 4), t.get("weight", "normal"), t.get("color", S["text"]),
         t.get("rot", 0), t.get("anchor", "middle"))

def tick(x, y, color):
    line(x - 2, y + 2, x + 2, y - 2, color, 0.4)

def dim(d):
    color, dashed = DIM_STYLES[d.get("style", "room")]
    da = 'stroke-dasharray="1.5,1"' if dashed else ""
    a, b, at, size = d["a"], d["b"], d["at"], d.get("size", 3.6)
    ext = d.get("ext")
    if d["o"] == "h":
        line(a, at, b, at, color, 0.3, da); tick(a, at, color); tick(b, at, color)
        if ext is not None:
            for x in (a, b):
                line(x, ext, x, at + (2 if at > ext else -2), color, 0.2)
        text((a + b) / 2, at - 2.6, d["label"], size, "bold", color)
    else:
        line(at, a, at, b, color, 0.3, da); tick(at, a, color); tick(at, b, color)
        if ext is not None:
            for y in (a, b):
                line(ext, y, at + (2 if at > ext else -2), y, color, 0.2)
        text(at - 2.6, (a + b) / 2, d["label"], size, "bold", color, rot=-90)

def shape2d(p):
    sh = p["shape"]
    fill = p.get("fill", "none"); stroke = p.get("stroke", "none"); sw = p.get("sw", 0.4)
    if sh == "rect":
        rect(*p["rect"], fill, stroke, sw)
    elif sh == "circle":
        (cx, cy), r = p["c"], p["r"]
        add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    elif sh == "poly":
        pts = " ".join(f"{x},{y}" for x, y in p["pts"])
        add(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    elif sh == "path":
        add(f'<path d="{p["d"]}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    elif sh == "line":
        (x1, y1), (x2, y2) = p["pts"]
        line(x1, y1, x2, y2, stroke, sw)

# ------------------------------------------------------------------ canvas
vx, vy, vw, vh = L["meta"]["svg"]["viewBox"]
sc = L["meta"]["svg"]["scale"]
add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vx} {vy} {vw} {vh}" '
    f'width="{vw*sc}" height="{vh*sc}" font-family="Helvetica, Arial, sans-serif">')
add(f'<title>{esc(L["meta"]["title"])}</title>')
rect(vx, vy, vx + vw, vy + vh, S["bg"])

# ------------------------------------------------------------------ sheds overhead (tint under the floors, so a balcony
# below a shed keeps its own colour), then floors, then the sheds' dashed outer edge
SHED = "#4a6378"
TER = L.get("terrace", {})
SHEDS = TER.get("sheds", [])
for sh in SHEDS:
    rect(*sh["rect"], "#e3e9ee")

# ------------------------------------------------------------------ floors
for rm in L["rooms"]:
    for r_ in rm["rects"]:
        rect(*r_, rm["color"])

for x1, y1, x2, y2 in shed_outline(L):
    line(x1, y1, x2, y2, SHED, 0.35, 'stroke-dasharray="3,1.5"')
# a mumty on the roof is overhead too: its own walls (those not standing on a wall of this floor) as dashed outlines
for mw in TER.get("mumty", {}).get("walls", []):
    rect(*mw["rect"], "none", UPPER_C, 0.3, 'stroke-dasharray="2,1.2"')

# ------------------------------------------------------------------ furniture (2D parts)
for f in L["furniture"]:
    for p in f["parts"]:
        if not p.get("only3d"):
            shape2d(p)

# ------------------------------------------------------------------ stair
st = L["stair"]
dash = 'stroke-dasharray="2,1.2"'
for fl in st["flights"]:
    x1, y1, x2, y2 = fl["rect"]
    upper = fl.get("upper")
    col, extra = ("#888", dash) if upper else ("#9a9a9a", "")
    n = fl["treads"]
    for k in range(1 if upper else 0, n + 1):
        if fl["up"] in ("W", "E"):
            x = x1 + (x2 - x1) * k / n
            line(x, y1, x, y2, col, 0.3, extra)
        else:
            y = y1 + (y2 - y1) * k / n
            line(x1, y, x2, y, col, 0.3, extra)
for ld in st["landings"]:
    if ld.get("upper"):
        rect(*ld["rect"], "none", "#777", 0.3, dash)

# ------------------------------------------------------------------ walls
for w in L["walls"]:
    x1, y1, x2, y2 = w["rect"]
    a, b = wall_extent(w)
    pts = [a] + [v for op in wall_openings(L, w["id"]) for v in op["span"]] + [b]
    for i in range(0, len(pts), 2):
        if w["axis"] == "x":
            rect(pts[i], y1, pts[i + 1], y2, S["wall"])
        else:
            rect(x1, pts[i], x2, pts[i + 1], S["wall"])

# window / exhaust symbols
W = walls_by_id(L)
for op in L["openings"]:
    if op["type"] in ("window", "exhaust"):
        w = W[op["wall"]]
        x1, y1, x2, y2 = w["rect"]
        a, b = op["span"]
        dashed = op.get("symbol") == "dashed"
        if w["axis"] == "x":
            rx1, ry1, rx2, ry2 = a, y1, b, y2
        else:
            rx1, ry1, rx2, ry2 = x1, a, x2, b
        rect(rx1, ry1, rx2, ry2, "#fbfbfb", "#555", 0.3, 'stroke-dasharray="1.5,1"' if dashed else "")
        t_ = wall_thickness(w)
        fracs = (1 / 3, 2 / 3) if t_ >= 9 else (0.12, 0.88)       # glazing lines; text goes between them
        if not dashed:
            for fr in fracs:
                if w["axis"] == "x":
                    yy = ry1 + (ry2 - ry1) * fr; line(rx1, yy, rx2, yy, "#666", 0.25)
                else:
                    xx = rx1 + (rx2 - rx1) * fr; line(xx, ry1, xx, ry2, "#666", 0.25)
        # tag + width × height inside the window / exhaust
        label = f"{op['id']} · {opening_size(op)}"
        band = t_ * (fracs[1] - fracs[0]) if not dashed else t_ * 0.7
        size = round(min(band * 0.82, (b - a) * 0.9 / (len(label) * 0.58)), 2)
        text((rx1 + rx2) / 2, (ry1 + ry2) / 2, label, size, "bold", "#1f5a85",
             rot=-90 if w["axis"] == "y" else 0)

# stair railings in place of a wall: light strip with the rail line and balusters
for w in L["walls"]:
    for a, b in w.get("railing_spans", []):
        x1, y1, x2, y2 = w["rect"]
        horiz = w["axis"] == "x"
        rx1, ry1, rx2, ry2 = (a, y1, b, y2) if horiz else (x1, a, x2, b)
        rect(rx1, ry1, rx2, ry2, "#f2f0ea", "#555", 0.3)
        # rail on the inner quarter of the strip; the outer half is left for the wall-name label
        mid = (ry1 + (ry2 - ry1) * 0.25) if horiz else (rx1 + (rx2 - rx1) * 0.75)
        if horiz:
            line(rx1, mid, rx2, mid, "#2f3a40", 0.6)
        else:
            line(mid, ry1, mid, ry2, "#2f3a40", 0.6)
        n = max(2, round((b - a) / 4))
        for k in range(n + 1):
            p_ = a + (b - a) * k / n
            if horiz:
                line(p_, mid - 0.9, p_, mid + 0.9, "#2f3a40", 0.3)
            else:
                line(mid - 0.9, p_, mid + 0.9, p_, "#2f3a40", 0.3)

# columns
for c in L.get("columns", []):
    x1, y1, x2, y2 = c["rect"]
    rect(x1, y1, x2, y2, S["wall"])
    line(x1, y1, x2, y2, "#777", 0.25); line(x2, y1, x1, y2, "#777", 0.25)
    text((x1 + x2) / 2, (y1 + y2) / 2, c["id"], 2.4, "bold", "#ffd88a")

# open top of stair column etc.
for ln in L["annotations"]["lines"]:
    if ln.get("style") == "upper":
        (ax, ay), (bx, by) = ln["pts"]
        line(ax, ay, bx, by, "#777", 0.3, dash)

# doors
for op in L["openings"]:
    sw_ = op.get("swing")
    if not sw_:
        continue
    (hx, hy), (lx, ly), (ax, ay) = sw_["hinge"], sw_["leaf"], sw_["closed"]
    r = math.hypot(lx - hx, ly - hy)
    line(hx, hy, lx, ly, "#333", 0.5)
    add(f'<path d="M{ax},{ay} A{r},{r} 0 0 {sw_["sweep"]} {lx},{ly}" fill="none" stroke="#777" '
        f'stroke-width="0.25" stroke-dasharray="1.2,1"/>')

# ------------------------------------------------------------------ labels
for w in L["walls"]:
    for t in w.get("labels", []):
        T(t)
for f in L["furniture"]:
    for t in f.get("labels", []):
        T(t)
for rm in L["rooms"]:
    for t in rm.get("labels", []):
        T(t)

# room wall names: own thickness × own length (room face), written inside the wall's black strip.
# label.mode "band": at = position along the wall; shift = offset across the strip (split strips);
# lines = 2 stacks name over size for short strips. mode "in": just inside the room (frac/off).
# A wall split by doors / windows / exhausts is labelled piece by piece (<wall>-1, <wall>-2 ...), each with its own
# length, in its own stretch of the strip; a piece too short for that gets a small label just beside it, in the room
# (label.pieces["<n>"] = {"at": [x, y], "anchor": ...} places it by hand).
RWC = S.get("room_wall", "#6b4fa0")
INWARD = {"N": (0, 1), "S": (0, -1), "E": (-1, 0), "W": (1, 0)}
CH = 0.56                                         # text width per character, as a share of the font size
for rw in L.get("room_walls", []):
    w = W[rw["wall"]]
    t = wall_thickness(w)
    name, size_txt = rw["id"], f"{thick(t)} × {fi(wall_length(L, rw))}"
    lab = rw.get("label", {"mode": "in"})
    vertical = w["axis"] == "y"
    # a face that is entirely a stair railing is named as a railing and written in dark text on the light strip
    fx1, fy1, fx2, fy2 = rw["face"]
    fa, fb = (min(fx1, fx2), max(fx1, fx2)) if fy1 == fy2 else (min(fy1, fy2), max(fy1, fy2))
    on_rail = any(s <= fa + 0.01 and fb <= e + 0.01 for s, e in w.get("railing_spans", []))
    parts = wall_parts(L, rw)
    pieces = [p for p in parts if p["kind"] == "piece"]
    if lab["mode"] == "band" and not on_rail and len(parts) > 1:
        x1, y1, x2, y2 = w["rect"]
        size = lab.get("size", 3.0 if t >= 9 else 2.3)
        mid = ((x1 + x2) / 2 if vertical else (y1 + y2) / 2) + lab.get("shift", 0)
        dx, dy = INWARD[rw["side"]]
        for p in pieces:
            # write the label in the longest stretch of the piece clear of corner / junction blocks on this strip
            cuts = []
            for j in L.get("junctions", []):
                jx1, jy1, jx2, jy2 = j["rect"]
                (s0, e0), (t0, t1) = ((jy1, jy2), (jx1, jx2)) if vertical else ((jx1, jx2), (jy1, jy2))
                lo_, hi_ = ((x1, x2) if vertical else (y1, y2))
                if t0 < hi_ - 0.01 and t1 > lo_ + 0.01 and s0 < p["b"] - 0.01 and e0 > p["a"] + 0.01:
                    cuts.append((max(s0, p["a"]), min(e0, p["b"])))
            free, pos = [], p["a"]
            for s0, e0 in sorted(cuts):
                if s0 > pos: free.append((pos, s0))
                pos = max(pos, e0)
            if p["b"] > pos: free.append((pos, p["b"]))
            fa_, fb_ = max(free or [(p["a"], p["b"])], key=lambda ab: ab[1] - ab[0])
            ln = p["b"] - p["a"]; at = (fa_ + fb_) / 2; room = fb_ - fa_
            size2 = min(size, t * 0.95 / 2.1)
            options = [([f"{p['name']} · {thick(t)} × {fi(ln)}"], size), ([f"{p['name']} · {fi(ln)}"], size),
                       ([p["name"], fi(ln)], size2)]
            fit = next(((ls, sz) for ls, sz in options if max(map(len, ls)) * sz * CH <= room - 1.5), None)
            if fit:
                ls, sz = fit
                for i, s_ in enumerate(ls):
                    d = (i - (len(ls) - 1) / 2) * sz * 1.05
                    x, y = (mid + d, at) if vertical else (at, mid + d)
                    text(round(x, 3), round(y, 3), s_, sz, "bold", S["wall_label"], rot=-90 if vertical else 0)
                continue
            hand = lab.get("pieces", {}).get(str(p["n"]), {})
            if vertical:
                x, y = (fx1 + dx * 2.0, at); anchor = "end" if dx < 0 else "start"
            else:
                x, y = (at, fy1 + dy * 3.2); anchor = "middle"
            x, y = hand.get("at", [x, y]); anchor = hand.get("anchor", anchor)
            text(round(x, 3), round(y, 3), f"{p['name']} · {fi(ln)}", 2.0, "bold", RWC, anchor=anchor)
        continue
    if on_rail:
        size_txt = f"{fi(wall_length(L, rw))} railing"
    if lab.get("compact"):
        size_txt = size_txt.replace(" × ", "×")
    if lab["mode"] == "band":
        x1, y1, x2, y2 = w["rect"]
        size = lab.get("size", 3.0 if t >= 9 else 2.3)
        mid = ((x1 + x2) / 2 if vertical else (y1 + y2) / 2) + lab.get("shift", 0)
        lines = [f"{name} · {size_txt}"] if lab.get("lines", 1) == 1 else [name, size_txt]
        step = size * 1.05
        for i, s in enumerate(lines):
            d = (i - (len(lines) - 1) / 2) * step
            x, y = (mid + d, lab["at"]) if vertical else (lab["at"], mid + d)
            text(round(x, 3), round(y, 3), s, size, "bold", S["text"] if on_rail else S["wall_label"],
                 rot=-90 if vertical else 0)
    else:
        x1, y1, x2, y2 = rw["face"]
        fr = lab.get("frac", 0.5); off = lab.get("off", 3.5)
        dx, dy = INWARD[rw["side"]]
        text(round(x1 + (x2 - x1) * fr + dx * off, 3), round(y1 + (y2 - y1) * fr + dy * off, 3),
             f"{name} · {size_txt}", 2.3, "bold", RWC, rot=-90 if vertical else 0)

# corner / junction blocks: outlined inside the strip, named J1.. with their own size
for j in L.get("junctions", []):
    x1, y1, x2, y2 = j["rect"]
    w_, h_ = x2 - x1, y2 - y1
    rect(x1 + 0.15, y1 + 0.15, x2 - 0.15, y2 - 0.15, "none", "#8a8a8a", 0.25)
    size_txt = f"{size_in(w_)} sq" if abs(w_ - h_) < 0.01 else f"{size_in(w_)}×{size_in(h_)}"
    vertical = h_ > w_ + 0.01
    long_, short = max(w_, h_), min(w_, h_)
    size = round(min(short * 0.9 / 2.15, long_ * 0.88 / (max(len(j["id"]), len(size_txt)) * 0.7)), 2)
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    for i, s in enumerate((j["id"], size_txt)):
        d = (i - 0.5) * size * 1.05
        x, y = (cx + d, cy) if vertical else (cx, cy + d)
        text(round(x, 3), round(y, 3), s, size, "bold", "#ffd88a", rot=-90 if vertical else 0)

# shed names: id + projection, then which way it faces and its length (corners included)
for sh in SHEDS:
    x1, y1, x2, y2 = sh["rect"]
    depth, length = shed_size(L, sh)
    vertical = W[sh["wall"]]["axis"] == "y"
    cx, cy = sh.get("label_at", ((x1 + x2) / 2, (y1 + y2) / 2))
    s1, s2 = (3.4, 2.6) if depth >= 36 else (2.9, 2.3)
    rows = [(f"{sh['id']} · {fi(depth)} shed", s1, "bold"),
            (f"faces {sh['faces']} · {fi(length)} long · roof slab level", s2, "normal")]
    for i, (s, size, wt) in enumerate(rows):
        d = (i - 0.5) * s1 * 1.2
        x, y = (cx + d, cy) if vertical else (cx, cy + d)
        text(round(x, 3), round(y, 3), s, size, wt, SHED, rot=-90 if vertical else 0)

# ------------------------------------------------------------------ annotations
A = L["annotations"]
# compass: plan north is up; the true-north arrow is turned by meta.orientation.true_north_deg (clockwise)
cp, ori = A.get("compass"), L["meta"].get("orientation")
if cp and ori:
    (cx, cy), r = cp["at"], cp["r"]
    a = math.radians(ori["true_north_deg"])
    ux, uy = math.sin(a), -math.cos(a)              # true north, in plan coordinates (y down)
    px, py = -uy, ux
    add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#888" stroke-width="0.3"/>')
    line(cx, cy, cx, cy - r, "#999", 0.3, 'stroke-dasharray="1.2,0.8"')
    text(cx, cy - r - 2.4, "plan N", 2.3, "normal", "#888")
    pts = [(cx + ux * r, cy + uy * r), (cx + px * 2.6, cy + py * 2.6),
           (cx - ux * r * 0.55, cy - uy * r * 0.55), (cx - px * 2.6, cy - py * 2.6)]
    add(f'<polygon points="{" ".join(f"{x:.3f},{y:.3f}" for x, y in pts)}" fill="#222"/>')
    text(round(cx + ux * (r + 3.6), 3), round(cy + uy * (r + 3.6), 3), "N", 4.2, "bold")
    text(cx, cy + r + 4, f"true N {ori['true_north_deg']}° right of plan N", 2.3, "normal", "#555")
for c in A.get("circles", []):
    (cx, cy), r = c["c"], c["r"]
    add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{c["stroke"]}" stroke-width="{c["sw"]}" '
        f'stroke-dasharray="{c.get("dash", "")}"/>')
for ln in A.get("lines", []):
    if ln.get("style") != "upper":
        color, dashed = DIM_STYLES[ln.get("style", "room")]
        (ax, ay), (bx, by) = ln["pts"]
        line(ax, ay, bx, by, color, 0.3, 'stroke-dasharray="1.5,1"' if dashed else "")
for p in A.get("paths", []):
    add(f'<path d="{p["d"]}" fill="none" stroke="{p["stroke"]}" stroke-width="{p["sw"]}"/>')
for d in A["dims"]:
    dim(d)
for t in A["texts"]:
    T(t)

add('</svg>')
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(o))
print("wrote", OUT)
