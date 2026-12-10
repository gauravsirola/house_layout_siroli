"""ONE-TIME migration: builds layout.json from the geometry that used to live in gen_plan.py.

layout.json is now the single source of truth for gen_plan.py (plan SVG), gen_legend.py
(legend SVG) and gen_3d.py (3D HTML). Edit layout.json, not this script.
This script refuses to overwrite an existing layout.json unless run with --force.

Units: inches. Origin: outer NW corner of the house. x grows east, y grows south.
"""
import json, math, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "regular/layout.json")
if os.path.exists(OUT) and "--force" not in sys.argv:
    sys.exit("layout.json already exists; it is the source of truth now. Use --force to overwrite.")

def fi(v):
    ft = int(v // 12); rem = v - ft * 12; whole = int(rem + 1e-9)
    s = f"{ft}'-{whole}"
    if abs(rem - whole - 0.5) < 1e-6:
        s += "½"
    return s + '"'

def r(v):  # tidy floats
    return round(v, 4) if isinstance(v, float) else v

def T(t, x, y, size=4, weight=None, color=None, rot=0, anchor=None):
    d = {"t": t, "at": [r(x), r(y)], "size": size}
    if weight: d["weight"] = weight
    if color: d["color"] = color
    if rot: d["rot"] = r(rot)
    if anchor: d["anchor"] = anchor
    return d

# ------------------------------------------------------------------ stair block geometry (from gen_plan.py)
SW = 42.0; TW = 4.5; TREAD = 12.0
LB = (-SW, 0.0); S4X = (-SW - TW, -SW); LW = (S4X[0] - SW, S4X[0]); S2X = (LW[0] - TW, LW[0])
XW = S2X[0]; XA = 48.0
YB_BOT = 310.5; YB_TOP = YB_BOT - 12 * TREAD; Y0 = YB_TOP - SW
YS1 = Y0 + TW; YS5 = YS1 + 48; YST = YS5 + TW; YL = YB_BOT + SW; YS3 = YL + TW
D5 = (Y0 + 13, Y0 + 43); D6 = (YS3 - 28.5 - 48, YS3 - 28.5)
YC = YB_TOP + 4 * TREAD; YTL = YC + SW
cC = (LW[0] + LW[1]) / 2; cB = (LB[0] + LB[1]) / 2
E3 = (cC - 12, cC + 12)
RISER = 137 / 23   # 5 15/16" nominal; 23 risers = 11'-5" floor to floor

STY = {"bg": "#fafaf8", "wall": "#1d1d1d", "dim": "#a9533f", "clear": "#3c7d77", "furn_fill": "#e4dcc6",
       "furn_stroke": "#8a826f", "text": "#222", "chain": "#555", "upper": "#777", "wall_label": "#fff"}
FS = STY["furn_stroke"]; DIM = STY["dim"]; CLR = STY["clear"]

L = {
    "meta": {
        "title": "2BHK PLAN LAYOUT · option: front landing",
        "subtitle": "1 unit = 1 inch · origin at NW outer corner of house",
        "legend_title": "2BHK · option: dog-leg stair on Wall D",
        "units": "inch",
        "axes": "x east, y south (plan); z up (3D)",
        "svg": {"viewBox": [-240, -80, 725, 555], "scale": 4},
    },
    "styles": STY,
    "levels": {"ceiling": 132, "slab": 5, "floor_to_floor": 137, "door_head": 84,
               "riser": r(RISER), "tread": TREAD, "risers": 23},
}

# ------------------------------------------------------------------ rooms (floor fills + labels)
def room_labels(x, y, name, dims, area=None, size=5):
    out = []
    lines = name.split("\n")
    for i, l in enumerate(lines):
        out.append(T(l, x, y + i * size * 1.05, size, "bold"))
    yy = y + len(lines) * size * 1.05
    out.append(T(dims, x, yy, 3.4))
    if area:
        out.append(T(area, x, yy + 4, 3, color="#555"))
    return out

STORE_L = YL - YST
rooms = [
    {"id": "master", "name": "Master bedroom", "rects": [[9, 9, 177, 153]], "color": "#f6f5f1",
     "labels": room_labels(93, 96, "MASTER\nBEDROOM", "14'-0\" × 12'-0\"", "168 sq ft")},
    {"id": "bed2", "name": "Bedroom 2", "rects": [[240, 9, 408, 153]], "color": "#f6f5f1",
     "labels": room_labels(345, 102, "BEDROOM 2", "14'-0\" × 12'-0\"", "168 sq ft")},
    {"id": "common_bath", "name": "Common bath", "rects": [[181.5, 9, 235.5, 99]], "color": "#e2ebee",
     "labels": room_labels(208.5, 17, "COMMON\nBATH", "4'-6\" × 7'-6\"", "34 sq ft", 3.8)},
    {"id": "lobby", "name": "Lobby", "rects": [[181.5, 99, 235.5, 157.5]], "color": "#f3eee3",
     "labels": room_labels(208.5, 114, "LOBBY", "4'-6\" × 4'-1½\"", None, 3.8)},
    {"id": "attached_bath", "name": "Attached bath", "rects": [[9, 153, 99, 217.5]], "color": "#e2ebee",
     "labels": room_labels(81, 163, "ATTACHED\nBATH", "7'-6\" × 5'-0\"", "38 sq ft", 3.4)
               + room_labels(81, 202, "SHOWER", "5'-0\" × 3'-0\"", None, 3)},
    {"id": "kitchen", "name": "Kitchen", "rects": [[9, 217.5, 151.5, 301.5], [99, 153, 151.5, 222]], "color": "#f3ead3",
     "labels": room_labels(104, 236, "KITCHEN", "11'-10½\" × 6'-7½\" + arm", "100 sq ft", 4.4)},
    {"id": "dining_living", "name": "Dining + living", "rects": [[151.5, 153, 408, 301.5]], "color": "#f4efe3",
     "labels": room_labels(262, 282, "DINING", "11'-0\" × 12'-0\"", "132 sq ft", 4.4)
               + room_labels(340, 250, "LIVING", "10'-0\" × 12'-0\"", "120 sq ft", 4.4)},
    {"id": "ext_wc", "name": "External WC", "rects": [[LW[0], YS1, LW[1], YS5]], "color": "#e2ebee",
     "labels": room_labels(cC, YS1 + 31, "EXT. WC", f"{fi(SW)} × {fi(YS5 - YS1)}", None, 3.6)},
    {"id": "store", "name": "Store + washing", "rects": [[LW[0], YS5, LW[1], YL]], "color": "#ebebea",
     "labels": [T("STORE + WASHING", cC - 5, 262, 4, "bold", rot=-90),
                T(f"{fi(SW)} × {fi(STORE_L)} clear · {round(SW * STORE_L / 144)} sq ft", cC - 0.5, 262, 2.6, rot=-90)]},
    {"id": "stair_column", "name": "Stair (flight B)", "rects": [[LB[0], Y0, LB[1], YL]], "color": "#efefee", "labels": []},
    {"id": "flight_a", "name": "Stair (flight A)", "rects": [[0, YB_BOT, XA, YL]], "color": "#efefee", "labels": []},
]
L["rooms"] = rooms

# ------------------------------------------------------------------ walls
# rect = [x1, y1, x2, y2]; axis = direction the wall runs; openings reference "openings" by id.
def W(id, kind, rect, axis, height, runs, label=None, extra_labels=()):
    d = {"id": id, "kind": kind, "rect": [r(v) for v in rect], "axis": axis, "height": height, "runs": runs}
    labs = []
    if label: labs.append(label)
    labs += list(extra_labels)
    if labs: d["labels"] = labs
    return d

def WL(t, x, y, rot=0, size=3.1):
    return T(t, x, y, size, "bold", STY["wall_label"], rot)

H = 132
s2x = (S2X[0] + S2X[1]) / 2
walls = [
    W("Wall A", "outer", [0, 301.5, 417, 310.5], "x", H, "S side (main entry), outer face",
      WL("WALL A · S · 9\" × 34'-9\"", 316, 306.1, size=3.6)),
    W("Wall B", "outer", [408, 0, 417, 310.5], "y", H, "E side, outer face",
      WL("WALL B · E · 9\" × 25'-10½\"", 412.6, 155, -90, 3.4)),
    W("Wall C", "outer", [0, 0, 417, 9], "x", H, "N side, outer face",
      WL("WALL C · N · 9\" × 34'-9\"", 300, 4.6, size=3.6)),
    W("Wall D", "outer", [0, 0, 9, 310.5], "y", H, "W side (stair block outside), outer face",
      WL("WALL D · W · 9\" × 25'-10½\"", 4.6, 250, -90, 3.6)),
    W("P1", "partition", [177, 9, 181.5, 153], "y", H, "Wall C to P4: master | common bath, lobby",
      WL("P1 · 4½\" × 12'-0\"", 179.3, 36, -90, 2.6), [WL("P1-1 · 8'-3\"", 179.3, 88, -90, 2.6)]),
    W("P2", "partition", [235.5, 9, 240, 153], "y", H, "Wall C to P4: common bath, lobby | bedroom 2",
      WL("P2 · 4½\" × 12'-0\"", 237.8, 36, -90, 2.6), [WL("P2-1 · 8'-3\"", 237.8, 88, -90, 2.6)]),
    W("P3", "partition", [181.5, 99, 235.5, 103.5], "x", H, "P1 to P2: common bath | lobby",
      WL("P3-1 · 1'-10½\"", 192.8, 101.3, size=2.0)),
    W("P4", "partition", [9, 153, 181.5, 157.5], "x", H, "Wall D to O1: master | attached bath, kitchen",
      WL("P4 · 4½\" × 14'-4½\"", 85, 155.3, size=2.7), [WL("P4-2 · 11'-7½\"", 150, 155.3, size=2.7)]),
    W("P5", "partition", [99, 157.5, 103.5, 217.5], "y", H, "P4 to P8: attached bath | kitchen",
      WL("P5 · 4½\" × 5'-0\"", 101.3, 189, -90, 2.6)),
    W("P6", "partition", [151.5, 250.5, 156, 301.5], "y", H, "O2 to Wall A: kitchen | dining",
      WL("P6 · 4½\" × 4'-3\"", 153.8, 276, -90, 2.6)),
    W("P7", "partition", [235.5, 153, 408, 157.5], "x", H, "O1 to Wall B: bedroom 2 | living",
      WL("P7 · 4½\" × 14'-4½\"", 320, 155.3, size=2.7)),
    W("P8", "partition", [9, 217.5, 103.5, 222], "x", H, "Wall D to the kitchen: attached bath | kitchen",
      WL("P8 · 4½\" × 7'-10½\"", 56, 219.8, size=2.7)),
    W("S1", "stair", [XW, Y0, LW[1], YS1], "x", 102, "N side, stair north face, over the ext. WC lane"),
    W("S2", "stair", [S2X[0], Y0, S2X[1], YS3], "y", 102, "W side, stair west face: ext. WC, store",
      WL(f"S2 · W · 4½\" × {fi(YS3 - Y0)}", s2x, D5[1] + 37, -90, 2.6),
      [WL(f"S2-2 · {fi(D6[0] - D5[1])}", s2x, D6[0] - 15, -90, 2.6), WL("S2-3", s2x, (D6[1] + YS3) / 2, -90, 2.4)]),
    W("S3", "stair", [XW, YL, XA, YS3], "x", 96, "S side, stair south face: store, corner landing, flight A",
      WL(f"S3 · S · 4½\" × {fi(XA - XW)}", (XW + XA) / 2, (YL + YS3) / 2, size=2.7)),
    W("S4", "stair", [S4X[0], Y0, S4X[1], YL], "y", 96, "S1 to S3: WC, flight C, store | flight B, corner landing",
      WL(f"S4 · 4½\" × {fi(YL - Y0)}", (S4X[0] + S4X[1]) / 2, 300, -90, 2.6)),
    W("S5", "stair", [LW[0], YS5, LW[1], YST], "x", 96, "S2 to S4: ext. WC | store",
      WL(f"S5 · 4½\" × {fi(SW)}", cC, (YS5 + YST) / 2, size=2.6)),
]
L["walls"] = walls

# ------------------------------------------------------------------ room walls
# Each wall face of a room gets its own name and its own length (measured along the room's face),
# independent of the structural wall it is part of. face = [x1, y1, x2, y2] on the room side.
# side gives the inward direction for the plan label; "frac" shifts the label along the face.
def RW(id, room, side, wall, face, frac=0.5, off=3.5):
    return {"id": id, "room": room, "side": side, "wall": wall, "face": [r(v) for v in face], "frac": frac, "off": off}

L["room_walls"] = [
    RW("MB-N", "Master bedroom", "N", "Wall C", [9, 9, 177, 9], 0.5, 9.5),
    RW("MB-E", "Master bedroom", "E", "P1", [177, 9, 177, 153], 0.3),
    RW("MB-S", "Master bedroom", "S", "P4", [9, 153, 177, 153], 0.78, 9),
    RW("MB-W", "Master bedroom", "W", "Wall D", [9, 9, 9, 153], 0.72),
    RW("B2-N", "Bedroom 2", "N", "Wall C", [240, 9, 408, 9], 0.5, 9.5),
    RW("B2-E", "Bedroom 2", "E", "Wall B", [408, 9, 408, 153], 0.3),
    RW("B2-S", "Bedroom 2", "S", "P7", [240, 153, 408, 153], 0.18, 9),
    RW("B2-W", "Bedroom 2", "W", "P2", [240, 9, 240, 153], 0.5, 27),
    RW("CB-N", "Common bath", "N", "Wall C", [181.5, 9, 235.5, 9], 0.5, 2.5),
    RW("CB-E", "Common bath", "E", "P2", [235.5, 9, 235.5, 99], 0.62, 2.5),
    RW("CB-S", "Common bath", "S", "P3", [181.5, 99, 235.5, 99], 0.62, 2.8),
    RW("CB-W", "Common bath", "W", "P1", [181.5, 9, 181.5, 99], 0.38, 2.5),
    RW("AB-N", "Attached bath", "N", "P4", [9, 157.5, 99, 157.5], 0.25, 22),
    RW("AB-E", "Attached bath", "E", "P5", [99, 157.5, 99, 217.5], 0.5, 6.5),
    RW("AB-S", "Attached bath", "S", "P8", [9, 217.5, 99, 217.5], 0.62, 2.5),
    RW("AB-W", "Attached bath", "W", "Wall D", [9, 157.5, 9, 217.5], 0.72, 2.5),
    RW("EW-N", "External WC", "N", "S1", [LW[0], YS1, LW[1], YS1], 0.5, 31),
    RW("EW-E", "External WC", "E", "S4", [LW[1], YS1, LW[1], YS5], 0.5, 2.5),
    RW("EW-S", "External WC", "S", "S5", [LW[0], YS5, LW[1], YS5], 0.5, 2.5),
    RW("EW-W", "External WC", "W", "S2", [LW[0], YS1, LW[0], YS5], 0.5, 2.5),
    RW("SR-N", "Store", "N", "S5", [LW[0], YST, LW[1], YST], 0.5, 22),
    RW("SR-E", "Store", "E", "S4", [LW[1], YST, LW[1], YL], 0.86, 2.5),
    RW("SR-S", "Store", "S", "S3", [LW[0], YL, LW[1], YL], 0.66, 2.5),
    RW("SR-W", "Store", "W", "S2", [LW[0], YST, LW[0], YL], 0.86, 2.5),
    RW("ST-E", "Staircase", "E", "Wall D", [0, Y0, 0, YB_BOT], 0.36, 2.5),
    RW("ST-W", "Staircase", "W", "S4", [LB[0], Y0, LB[0], YL], 0.36, 2.5),
    RW("ST-S", "Staircase", "S", "S3", [LB[0], YL, XA, YL], 0.5, 10),
    RW("ST-N", "Staircase", "N", "Wall A", [0, YB_BOT, XA, YB_BOT], 0.5, 2.5),
]

# ------------------------------------------------------------------ openings
# span = [from, to] along the wall axis. Doors: swing in plan = hinge, open leaf end, closed end, arc sweep.
def door(id, wall, span, room, pos, h_, swing):
    return {"id": id, "type": "door", "wall": wall, "span": [r(v) for v in span], "height": 84, "sill": 0,
            "room": room, "position": pos, "swing": {k: [r(a) for a in v] if isinstance(v, (list, tuple)) else v
                                                    for k, v in swing.items()}}

def win(id, wall, span, sill, h_, room, pos, typ="window", symbol="window"):
    return {"id": id, "type": typ, "wall": wall, "span": [r(v) for v in span], "sill": sill, "height": h_,
            "room": room, "position": pos, "symbol": symbol}

openings = [
    door("MD", "Wall A", [354, 402], "Living (entry)", "0'-6\" from Wall B", 84,
         {"hinge": [402, 301.5], "leaf": [402, 253.5], "closed": [354, 301.5], "sweep": 1}),
    door("D1", "P1", [108, 150], "Master bedroom", "0'-3\" from P4", 84,
         {"hinge": [177, 150], "leaf": [135, 150], "closed": [177, 108], "sweep": 0}),
    door("D2", "P2", [108, 150], "Bedroom 2", "0'-3\" from P7", 84,
         {"hinge": [240, 150], "leaf": [282, 150], "closed": [240, 108], "sweep": 1}),
    door("D3", "P4", [12, 42], "Attached bath", "0'-3\" from Wall D", 84,
         {"hinge": [12, 157.5], "leaf": [12, 187.5], "closed": [42, 157.5], "sweep": 1}),
    door("D4", "P3", [204, 234], "Common bath", "0'-1½\" from P2", 84,
         {"hinge": [234, 99], "leaf": [234, 69], "closed": [204, 99], "sweep": 1}),
    door("D5", "S2", list(D5), "External WC (under the mid landing)", "west face, north end, opens out", 84,
         {"hinge": [XW, D5[1]], "leaf": [XW - 30, D5[1]], "closed": [XW, D5[0]], "sweep": 0}),
    door("D6", "S2", list(D6), "Store + washing (under stair)",
         "west face at the south-west corner, opens out; wide for the washing machine", 84,
         {"hinge": [XW, D6[1]], "leaf": [XW - 48, D6[1]], "closed": [XW, D6[0]], "sweep": 0}),
    win("E3", "S1", list(E3), 66, 18, "External WC exhaust", "north face of the stair block, centred over the WC", "exhaust"),
    {"id": "O1", "type": "opening", "wall": None, "walls": "P4 / P7", "width": 54, "height": 84,
     "room": "Lobby ↔ dining", "position": "full lobby width, P1 to P2"},
    {"id": "O2", "type": "opening", "wall": None, "walls": "P4 / P6", "width": 93, "height": 84,
     "room": "Kitchen ↔ dining", "position": "against P4"},
    win("W1", "Wall A", [97.5, 145.5], 42, 42, "Kitchen window", "0'-6\" from P6"),
    win("W2", "Wall A", [213, 273], 36, 48, "Dining window", "centred between pooja and TV unit, 1'-9\" each side"),
    win("W3", "Wall B", [199.5, 259.5], 36, 48, "Living window", "centred, 3'-6\" each side"),
    win("W4", "Wall B", [51, 111], 36, 48, "Bedroom 2 window", "centred, 3'-6\" each side"),
    win("W5", "Wall D", [51, 111], 36, 48, "Master bedroom window", "centred, 3'-6\" each side"),
    win("E1", "Wall D", [163.5, 187.5], 60, 18, "Attached bath exhaust",
        "into the open space under flight B (underside about 7'-0\" here)", "exhaust"),
    win("E2", "Wall C", [196.5, 220.5], 66, 18, "Common bath exhaust", "centred, 1'-3\" each side", "exhaust", "dashed"),
]
L["openings"] = openings

# ------------------------------------------------------------------ furniture & fixtures
# parts: rect [x1,y1,x2,y2] | circle {c, r} | poly [[x,y],...] | path d (2D only) | line (2D only)
# z = [bottom, top] in inches for 3D; omit z for 2D-only marks; "only3d": true for 3D-only parts.
def P(shape, fill=None, stroke=None, sw=0.4, z=None, **kw):
    d = {"shape": shape}
    if fill: d["fill"] = fill
    if stroke: d["stroke"] = stroke; d["sw"] = sw
    if z: d["z"] = z
    d.update({k: v for k, v in kw.items()})
    return d

furn = []
def F(id, parts, labels=(), color3d=None):
    d = {"id": id, "parts": parts}
    if labels: d["labels"] = list(labels)
    if color3d: d["color3d"] = color3d
    furn.append(d)

for name, x1 in (("bed_master", 45), ("bed_2", 300)):
    F(name, [
        P("rect", "#f1efe9", FS, 0.4, [0, 22], rect=[x1, 9, x1 + 72, 90]),
        P("rect", "#8a7556", z=[0, 42], rect=[x1, 9, x1 + 72, 15]),
        P("rect", "#f8f7f3", FS, 0.3, [22, 26], rect=[x1 + 4, 18, x1 + 34, 33]),
        P("rect", "#f8f7f3", FS, 0.3, [22, 26], rect=[x1 + 38, 18, x1 + 68, 33]),
    ], [T("KING BED", x1 + 36, 52, 3.3, "bold"), T("6'-0\" × 6'-9\"", x1 + 36, 56.5, 3)])

F("wardrobe_master", [P("rect", "#d9d0b6", FS, 0.4, [0, 84], rect=[153, 9, 177, 93])],
  [T("WARDROBE 7'-0\" × 2'-0\"", 165, 51, 3, rot=-90)])
F("wardrobe_2", [P("rect", "#d9d0b6", FS, 0.4, [0, 84], rect=[240, 9, 264, 99])],
  [T("WARDROBE 7'-6\" × 2'-0\"", 252, 54, 3, rot=-90)])
for name, x1 in (("tv_master", 57), ("tv_2", 312)):
    F(name, [P("rect", "#e9e4d6", FS, 0.3, [0, 24], rect=[x1, 147, x1 + 48, 153]),
             P("rect", "#222222", z=[34, 60], rect=[x1 + 4, 151.5, x1 + 44, 153], only3d=True)],
      [T("TV UNIT 4'-0\" × 0'-6\"", x1 + 24, 150, 2.4)])

F("cb_wc", [P("rect", "#f8f8f6", FS, 0.3, [0, 16], rect=[181.5, 61.5, 208.5, 77])], [T("WC", 195, 69.3, 3)])
F("cb_basin", [P("rect", "#cfdde2", FS, 0.3, [28, 33], rect=[181.5, 77, 199.5, 99])], [T("basin", 190.5, 88, 2.8)])
F("ab_basin", [P("rect", "#cfdde2", FS, 0.3, [28, 33], rect=[44, 157.5, 62, 175])], [T("basin", 53, 166, 2.8)])
F("ab_wc", [P("rect", "#f8f8f6", FS, 0.3, [0, 16], rect=[26, 190.5, 44, 217.5])], [T("WC", 35, 204, 3)])
F("shower", [P("rect", "#d8e6ec", "#6f8890", 0.3, [0, 2], rect=[63, 157.5, 99, 217.5]),
             P("line", stroke="#6f8890", sw=0.25, pts=[[63, 157.5], [99, 217.5]]),
             P("line", stroke="#6f8890", sw=0.25, pts=[[99, 157.5], [63, 217.5]])])

F("k1_sink_counter", [P("rect", "#ece4cf", FS, 0.35, [0, 34], rect=[9, 222, 33, 301.5]),
                      P("rect", "#d7e2e6", FS, 0.3, [34, 35], rect=[12, 236, 30, 258]),
                      P("circle", None, "#666", 0.3, c=[21, 251], r=2)],
  [T("sink", 21, 241, 2.6), T("K1 · SINK COUNTER", 21, 280, 2.7, "bold", rot=-90), T("6'-7½\" × 2'-0\"", 26, 280, 2.5, rot=-90)])
F("k2_hob_counter", [P("rect", "#ece4cf", FS, 0.35, [0, 34], rect=[33, 277.5, 151.5, 301.5]),
                     P("circle", None, "#555", 0.35, [34, 34.6], c=[113.5, 290], r=6.5),
                     P("circle", None, "#555", 0.35, [34, 34.6], c=[129.5, 290], r=6.5)],
  [T("K2 · HOB COUNTER", 72, 288, 2.8, "bold"), T("9'-10½\" × 2'-0\"", 72, 292.5, 2.6), T("hob", 121.5, 281.5, 2.7)],
  color3d="#333333")
F("fridge", [P("rect", "#ece4cf", FS, 0.35, [0, 66], rect=[103.5, 157.5, 133.5, 187.5])],
  [T("FRIDGE", 118.5, 170, 3, "bold"), T("2'-6\" × 2'-6\"", 118.5, 174.5, 2.6)])
F("pooja", [P("rect", "#f0d98a", "#a89050", 0.35, [0, 36], rect=[156, 289.5, 192, 301.5])],
  [T("POOJA 3'-0\" × 1'-0\"", 174, 295.5, 2.6)])

chairs = []
for k in range(6):
    a = math.radians(k * 60 + 30)
    cx, cy = 222 + 40 * math.cos(a), 223.5 + 40 * math.sin(a)
    chairs.append(P("rect", "#b9a888", z=[0, 18], rect=[r(cx - 8), r(cy - 8), r(cx + 8), r(cy + 8)], only3d=True))
F("dining_table", [P("circle", "#ece5d2", "#6b6350", 0.4, [0, 30], c=[222, 223.5], r=30)] + chairs,
  [T("TABLE ø5'-0\"", 222, 221.5, 3, "bold"), T("round, 6 seats", 222, 226, 2.7)])

F("l_sofa", [
    P("poly", "#ddd3b8", FS, 0.4, [0, 17], pts=[[288, 157.5], [408, 157.5], [408, 241.5], [372, 241.5], [372, 193.5], [288, 193.5]]),
    P("path", None, FS, 0.3, d="M288,163.5 H402 V241.5"),
    P("rect", "#cfc4a6", z=[17, 32], rect=[288, 157.5, 408, 163.5], only3d=True),
    P("rect", "#cfc4a6", z=[17, 32], rect=[402, 163.5, 408, 241.5], only3d=True),
] + [P("line", stroke="#a39a82", sw=0.25, pts=[[x, 163.5], [x, 193.5]]) for x in (309, 330, 351, 372)]
  + [P("line", stroke="#a39a82", sw=0.25, pts=[[372, 217.5], [402, 217.5]])],
  [T("L SOFA", 330, 178, 3), T("7'-0\" seat front", 330, 189.5, 3, "bold", CLR),
   T("10'-0\" back on P7", 348, 160.5, 2.8, "bold", "#333"), T("4'-0\" seat front", 376, 217.5, 2.7, "bold", "#333", -90),
   T("7'-0\" back on Wall B", 405, 199.5, 2.7, "bold", "#333", -90)])
F("coffee_table", [P("rect", "#ddd3b8", FS, 0.4, [0, 16], rect=[306, 211.5, 354, 232.5])],
  [T("COFFEE TABLE", 330, 220.5, 3, "bold"), T("4'-0\" × 1'-9\"", 330, 225, 2.7)])
F("tv_living", [P("rect", "#e9e4d6", FS, 0.35, [0, 20], rect=[294, 283.5, 348, 301.5]),
                P("rect", "#222222", z=[30, 60], rect=[299, 299, 343, 300.5], only3d=True)],
  [T("TV UNIT 4'-6\" × 1'-6\"", 321, 292.5, 2.8)])
F("wm", [P("rect", "#e2ddd0", FS, 0.3, [0, 34], rect=[LW[0], D6[1], LW[0] + 24, YL])],
  [T("WM", LW[0] + 12, D6[1] + 10, 3, "bold"), T("2'-0\" × 2'-0\"", LW[0] + 12, D6[1] + 15, 2.2)])
F("ext_wc", [P("rect", "#f8f8f6", FS, 0.3, [0, 16], rect=[cC - 9, YS1, cC + 9, YS1 + 27])], [T("WC", cC, YS1 + 13.5, 3)])
L["furniture"] = furn

# ------------------------------------------------------------------ stair
# A flight's treads run from the low end toward "up". Tread i (1..n) top = (start + i) risers.
# A landing's top = "riser" count × riser. "upper": drawn dashed in plan (above the ground floor).
L["stair"] = {
    "width": SW,
    "flights": [
        {"id": "A", "rect": [0, YB_BOT, XA, YL], "up": "W", "treads": 4, "start": 0},
        {"id": "B", "rect": [LB[0], YB_TOP, LB[1], YB_BOT], "up": "N", "treads": 12, "start": 5},
        {"id": "C", "rect": [LW[0], YB_TOP, LW[1], YC], "up": "S", "treads": 4, "start": 18, "upper": True},
    ],
    "landings": [
        {"id": "L1", "rect": [LB[0], YB_BOT, LB[1], YL], "riser": 5, "solid": True},
        {"id": "mid", "rect": [LW[0], Y0, 0, YB_TOP], "riser": 18, "upper": True},
        {"id": "top", "rect": [LW[0], YC, LW[1], YTL], "riser": 23, "upper": True},
    ],
    "slabs": [
        {"id": "store_roof", "name": "roofed end +8'-0\"", "rect": [S2X[0], YTL, S4X[1], YS3], "z": [96, 101]},
    ],
}

# ------------------------------------------------------------------ 2D annotations
dims, texts, lines, paths, circles = [], [], [], [], []
def dimh(a, b, at, label, style="room", size=3.6, ext=None):
    d = {"o": "h", "a": r(a), "b": r(b), "at": r(at), "label": label, "style": style, "size": size}
    if ext is not None: d["ext"] = r(ext)
    dims.append(d)
def dimv(at, a, b, label, style="room", size=3.6, ext=None):
    d = {"o": "v", "a": r(a), "b": r(b), "at": r(at), "label": label, "style": style, "size": size}
    if ext is not None: d["ext"] = r(ext)
    dims.append(d)
def chain_h(at, pts, labels, size=3.2):
    for (a, b), l in zip(zip(pts, pts[1:]), labels): dimh(a, b, at, l, "chain", size)
def chain_v(at, pts, labels, size=3.2):
    for (a, b), l in zip(zip(pts, pts[1:]), labels): dimv(at, a, b, l, "chain", size)

# store internal dimensions
dimv(LW[0] + 4.5, YST, D6[0], f"{fi(D6[0] - YST)} S5 to D6", "room", 2.5)
dimv(LW[0] + 4.5, D6[0], D6[1], "D6 4'-0\"", "room", 2.5)
dimv(LW[0] + 4.5, D6[1], YL, fi(YL - D6[1]), "room", 2.3)
dimv(LW[1] - 10, YST, YC, f"flight C above {fi(YC - YST)}", "upper", 2.3)
dimv(LW[1] - 10, YC, YTL, f"top landing {fi(YTL - YC)}", "upper", 2.3)
dimv(LW[1] - 10, YTL, YL, f"roofed end +8'-0\" · {fi(YL - YTL)}", "upper", 2.3)
dimv(LW[1] - 4, YST, YL, f"{fi(STORE_L)} clear", "room", 2.7)
dimh(LW[0], LW[1], D6[0] + 36, fi(SW), "room", 2.7)

# interior dimensions
dimh(9, 177, 126, "14'-0\""); dimh(240, 408, 126, "14'-0\"")
dimv(140, 9, 153, "12'-0\""); dimv(287, 9, 153, "12'-0\"")
for a, b in ((9, 45), (117, 153), (264, 300), (372, 408)):
    dimh(a, b, 45, "3'-0\"", "clear", 3)
dimv(64, 90, 147, "4'-9\" bed to TV", "clear", 2.8); dimv(366, 90, 147, "4'-9\" bed to TV", "clear", 2.8)
dimh(181.5, 235.5, 49, "4'-6\""); dimv(230, 9, 99, "7'-6\"")
dimh(181.5, 235.5, 131, "4'-6\""); dimv(228, 103.5, 153, "4'-1½\"", size=2.8)
dimh(181.5, 235.5, 167, "O1 4'-6\" opening", size=3)
dimh(9, 99, 189, "7'-6\""); dimv(97, 157.5, 217.5, "5'-0\"")
dimh(103.5, 151.5, 199, "4'-0\""); dimv(146, 157.5, 301.5, "12'-0\"")
dimv(164, 157.5, 250.5, "O2 7'-9\" opening", size=3)
dimh(9, 151.5, 256, "11'-10½\"")
dimh(33, 151.5, 270, "9'-10½\" K1 to P6", "clear", 3)
dimv(66, 222, 277.5, "4'-7½\" P8 to K2", "clear", 2.6)
dimv(222, 157.5, 193.5, "3'-0\"", "clear", 3); dimv(222, 253.5, 301.5, "4'-0\"", "clear", 3)
dimh(156, 192, 223.5, "3'-0\"", "clear", 3)
dimh(252, 306, 223.5, "4'-6\" table to coffee table", "clear", 2.8)
dimh(156, 408, 264, "21'-0\""); dimv(288, 157.5, 301.5, "12'-0\"")
dimv(292.5, 157.5, 193.5, "3'-0\"", "furn", 2.8)
dimv(297, 193.5, 283.5, "7'-6\" sofa to TV", "clear", 2.8)
dimv(311, 232.5, 283.5, "4'-3\" table to TV", "clear", 2.8)
dimv(316, 193.5, 211.5, "1'-6\"", "clear", 2.8)
dimh(354, 372, 222, "1'-6\"", "clear", 2.8)
dimh(372, 402, 238, "3'-0\"", "furn", 2.8)
ang = math.atan2(223.5 - 289.5, 222 - 192)
ex, ey = 222 - 30 * math.cos(ang), 223.5 - 30 * math.sin(ang)
lines.append({"pts": [[192, 289.5], [r(ex), r(ey)]], "style": "clear"})
texts.append(T("3'-6½\" pooja to table", (192 + ex) / 2 - 2.5, (289.5 + ey) / 2, 2.7, "bold", CLR, math.degrees(ang)))
circles.append({"c": [222, 223.5], "r": 54, "stroke": "#888", "sw": 0.25, "dash": "1.5,1"})
texts.append(T("chairs ø9'-0\"", 240, 274.5, 2.7))

# outer chains
chain_h(-40, [9, 177], ["14'-0\""]); chain_h(-40, [181.5, 235.5], ["4'-6\""]); chain_h(-40, [240, 408], ["14'-0\""])
chain_h(-24, [0, 196.5, 220.5, 417], ["C-1 16'-4½\"", "E2 exhaust 2'-0\"", "C-2 16'-4½\""])
chain_h(370, [0, 97.5, 145.5, 213, 273, 354, 402, 417],
        ["A-1 8'-1½\"", "W1 kitchen 4'-0\"", "A-2 5'-7½\"", "W2 dining 5'-0\"", "A-3 6'-9\"", "MD 4'-0\"", "A-4 1'-3\""])
chain_h(386, [9, 151.5], ["11'-10½\""]); chain_h(386, [156, 408], ["21'-0\""])
chain_v(438, [0, 51, 111, 199.5, 259.5, 310.5],
        ["B-1 4'-3\"", "W4 bedroom 2 5'-0\"", "B-2 7'-4½\"", "W3 living 5'-0\"", "B-3 4'-3\""])
chain_v(454, [9, 153], ["12'-0\""]); chain_v(454, [157.5, 301.5], ["12'-0\""])
LX = XW - 60
chain_v(LX, [Y0, D5[0], D5[1], D6[0], D6[1], YS3],
        [f"S2-1 {fi(D5[0] - Y0)}", "D5 2'-6\"", f"S2-2 {fi(D6[0] - D5[1])}", "D6 4'-0\"", f"S2-3 {fi(YS3 - D6[1])}"], 2.9)
chain_v(LX - 16, [0, 51, 111, 163.5, 187.5, 310.5],
        ["D-1 4'-3\"", "W5 master 5'-0\"", "D-2 4'-4½\"", "E1 2'-0\"", "D-3 10'-3\""])
chain_v(LX - 32, [9, 153], ["12'-0\""]); chain_v(LX - 32, [157.5, 217.5], ["5'-0\""]); chain_v(LX - 32, [222, 301.5], ["6'-7½\""])
chain_v(LX - 48, [0, Y0, 310.5, YS3], [f"{fi(Y0)} house corner to stair", fi(310.5 - Y0), fi(YS3 - 310.5)])
chain_v(LX - 64, [0, 310.5], ["25'-10½\" overall"])
chain_v(LX - 76, [Y0, YS3], [f"S2 {fi(YS3 - Y0)} · stair block overall (N-S)"], 2.9)
chain_h(Y0 - 9, [XW, E3[0], E3[1], LW[1]], [f"S1-1 {fi(E3[0] - XW)}", "E3 2'-0\"", f"S1-2 {fi(LW[1] - E3[1])}"], 2.3)
dimh(0, 417, -58, "34'-9\" overall (N)", "overall", 4.2, ext=0)
dimh(0, 417, 402, "34'-9\" overall (S, entry side)", "overall", 4.2, ext=310.5)
chain_h(416, [XW, 0, XA], [fi(-XW), fi(XA)])
dimh(XW, XA, 430, f"S3 {fi(XA - XW)} · stair block overall (E-W)", "chain", 3.4, ext=YS3)
dimh(XW, 417, 446, f"{fi(417 - XW)} overall incl. stair block", "overall", 4.2, ext=YS3)

# stair marks
cA = (YB_BOT + YL) / 2; cM = (Y0 + YB_TOP) / 2
paths.append({"d": f"M{XA},{cA} H{cB} V{cM} H{cC} V{YC - 2}", "stroke": DIM, "sw": 0.35})
paths.append({"d": f"M{cC - 2.5},{YC - 7.5} L{cC},{YC - 2} L{cC + 2.5},{YC - 7.5}", "stroke": DIM, "sw": 0.35})
lines.append({"pts": [[LB[0], Y0], [LB[1], Y0]], "style": "upper"})   # open top of stair column
texts += [
    T("MID LANDING", cB + 3, Y0 + 13, 2.5, "bold"), T("+8'-11\" over WC", cB + 3, Y0 + 17, 2.3),
    T(f"{fi(-LW[0])} × {fi(SW)}", cB + 3, Y0 + 21, 2.3),
    T("open to the back", cB + 3, Y0 + 29, 2.3), T("← E1 air", cB + 3, Y0 + 33, 2.3),
    T("FLIGHT B · 12 treads · " + fi(SW) + " wide", cB + 8, 240, 2.5, rot=-90),
    T("L1 +2'-6\"", cB, YL - 7, 2.5), T(f"{fi(SW)} × {fi(SW)}", cB, YL - 3.5, 2.2),
    T("FLIGHT A · 4 treads", XA / 2, YL - 5, 2.4), T("UP", XA + 10, cA, 3.4, "bold", DIM),
]

# small annotations, door tags
for x, y, s in [(168, 146, "P1-2 · 0'-3\""), (251, 146, "P2-2 · 0'-3\""), (19, 149.5, "P4-1 · 0'-3\""),
                (194, 107, "P3 · 4½\" × 4'-6\""), (224, 107, "P3-2 · 0'-1½\"")]:
    texts.append(T(s, x, y, 2.3, "bold"))
for x, y, s in [(184, 141, "D1"), (233, 141, "D2"), (27, 160.5, "D3"), (219, 96, "D4"),
                (XW + 2, sum(D5) / 2, "D5"), (XW + 2, sum(D6) / 2, "D6"), (208.5, 160, "O1"), (169, 205, "O2")]:
    texts.append(T(s, x, y, 2.6, None, DIM, -90 if s in ("D1", "D2", "D5", "D6", "O2") else 0))
texts += [T("MD", 378, 306, 3, "bold", DIM), T("ENTRY", 378, 282, 3, "bold", DIM), T("E3", sum(E3) / 2, Y0 - 3, 2.6)]

NX = XW + 30
texts += [
    T("STAIR · 5 + 13 + 5 risers × 5 15/16\" · treads 1'-0\"", NX, Y0 - 38, 2.9, "bold"),
    T(f"flights {fi(SW)} wide · landings +2'-6\", +8'-11\", +11'-5\"", NX, Y0 - 32.5, 2.9, "bold"),
    T(f"S1 · N · 4½\" × {fi(LW[1] - XW)} (pieces S1-1, S1-2 below)", NX, Y0 - 25, 2.7, "bold"),
    T(L["meta"]["title"], 410, 462, 4.5, "bold", anchor="end"),
    T(L["meta"]["subtitle"], 410, 468, 3, None, "#666", anchor="end"),
]
L["annotations"] = {"dims": dims, "texts": texts, "lines": lines, "paths": paths, "circles": circles}

# ------------------------------------------------------------------ legend text (walls/doors tables are generated)
L["legend"] = {
    "summary": [
        ["Built-up", "house 899 + stair block 166 = 1065 sq ft · 9\" outer, 4½\" inner"],
        ["Living", "10'-0\" × 12'-0\" (SE) · L sofa 10'-0\" × 7'-0\", 6-7 seats · TV unit 4'-6\""],
        ["Dining", "11'-0\" × 12'-0\" (SW) · round table ø5'-0\", 6 seats, 3'-0\" from P4 and P6"],
        ["Pooja", "3'-0\" × 1'-0\" on Wall A in the corner with P6, facing north"],
        ["Kitchen", "L, 100 sq ft · K1 sink on Wall D, K2 hob under W1 · fridge in the P4 / P5 corner · O2 7'-9\" to dining"],
        ["Master", "14'-0\" × 12'-0\" (NW) · king bed, head on Wall C · attached bath"],
        ["Bedroom 2", "14'-0\" × 12'-0\" (NE) · king bed, head on Wall C"],
        ["Attached bath", "7'-6\" × 5'-0\" along P4, off the master (D3) · basin, WC, shower · exhaust E1 into the space under the stair"],
        ["External WC", "3'-6\" × 4'-0\" under the mid landing (+8'-11\", about 8'-5\" clear) · WC only · door D5 · exhaust E3"],
        ["Common bath", "4'-6\" × 7'-6\" off the lobby (D4)"],
        ["Lobby", "4'-6\" × 4'-1½\" · bedroom doors D1, D2 · open to dining (O1)"],
        ["Stair block", "11'-9\" (E-W) × 19'-4½\" (N-S) overall, L-shaped, 166 sq ft · starts 10'-4½\" from the NW corner, runs 3'-10½\" past Wall A"],
        ["Stair", "3'-6\" flights · A 4 treads, L1 3'-6\" sq at +2'-6\" · B 12 treads up Wall D, mid 7'-4½\" × 3'-6\" at +8'-11\" · C 4 to +11'-5\""],
        ["Store", "3'-6\" × 14'-3\" clear, 50 sq ft · under flight C (2'-9\") and the top landing (3'-6\") + roofed end (8'-0\") · washing machine · door D6"],
    ],
    "wall_notes": [
        "S1-S5: stair block walls, 4½\" (east side is Wall D of the house).",
        "Outer walls measured along the outer face; inner walls end to end between the walls they meet.",
        "Pieces: the solid wall between openings, named <wall>-<n>; outer pieces include the corners.",
    ],
    "assumptions": [
        "Ceiling 11'-0\" clear (given); 5\" slab assumed, so floor to floor 11'-5\".",
        "Doors 7'-0\" high. Window heads 7'-0\"; sills 3'-0\", kitchen 3'-6\" (above the counter).",
        "Exhausts E1, E2 (2'-0\" wide) and E3 (1'-6\"): 1'-6\" high at a 5'-6\" sill.",
        "Table ø5'-0\" (6 seats) and chair zone ø9'-0\" as drawn on the image.",
        "King beds 6'-0\" × 6'-9\" incl. a 6\" headboard (the image showed 6'-6\" × 5'-0\").",
    ],
}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(L, f, ensure_ascii=False, indent=1)
print("wrote", OUT)
