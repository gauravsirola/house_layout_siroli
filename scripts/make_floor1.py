"""One-time script: create regular/layout_floor1.json (the 1st floor) from regular/layout.json.

The 1st floor is an independent 2BHK stacked on the ground-floor walls:
- the same rooms, doors and windows, except bedroom 2's window W4 becomes door D7 onto the NE balcony,
  and the attached-bath exhaust E1 is raised to clear the new stair;
- the ground-floor sheds become a 4'-0" balcony on the SE and NE sides (the SE one is the entry walk)
  and a 2'-0" back terrace on the NW and SW sides, behind the bedrooms; every one is walled on the
  shed edge, not on the room edge, and they join round the north corner;
- the external stair continues to the roof: flight B2 directly over flight B, landing M2, flight C2
  back over the walkway, then T2 + roof walk W2 inside a mumty with door D8 onto the roof;
- the roof repeats the ground floor's sheds, with the terrace parapet on their edges.
Heights in the file are from the 1st-floor level (+11'-5" above ground).

After this, layout_floor1.json is the source for the 1st floor: edit it, not this script.
It refuses to overwrite the file unless --force is given.
Usage: python scripts/make_floor1.py [--force]"""
import copy, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layoutlib import ROOT, load, fi

OUT = os.path.join(ROOT, "regular", "layout_floor1.json")
if os.path.exists(OUT) and "--force" not in sys.argv:
    sys.exit(f"{OUT} exists; pass --force to overwrite it")

G = load(os.path.join(ROOT, "regular", "layout.json"))
R = G["levels"]["riser"]
HX, HY = 417, 310.5                                   # house outer corner (SE)
inside = lambda x, y: 0 <= x <= HX and 0 <= y <= HY
P = "1"                                               # prefix for 1st-floor wall and junction names
UPPER = G["styles"]["upper"]

# ------------------------------------------------------------------ geometry of the stair to the roof
B2 = [-42.0, 171.0, 0.0, 315.0]          # 12 treads up north, directly over flight B (4½" further south)
M2 = [-88.5, 129.0, 0.0, 171.0]          # landing after 13 risers
C2 = [-88.5, 171.0, -46.5, 279.0]        # 9 treads back south, over flight C, the landing and the walkway
T2 = [-88.5, 279.0, -46.5, 321.0]        # arrival at the roof (23 risers)
W2 = [-46.5, 279.0, 0.0, 321.0]          # roof walk across to the mumty door
MUMTY_TOP = 233.0                         # 8'-0" above the roof (137)

# headroom checks (from the tread or landing below to the soffit above; waist slab 6")
head_B = (23 + 12 - 1) * R - 6 - (5 + 12) * R     # B2 over B (same tread line)
head_C = (35 + 1) * R - 6 - (18 + 2) * R          # C2 over C (C2 sits 4½" behind)
head_M = 36 * R - G["levels"]["slab"] - 18 * R    # M2 over the mid landing
head_min = min(head_B, head_C, head_M)

L = {
    "meta": {
        "title": "1ST FLOOR PLAN · independent 2BHK over the ground floor",
        "subtitle": "1 unit = 1 inch · origin at NW outer corner of house · heights from the 1st floor",
        "legend_title": "1st floor · independent 2BHK · stair continues to the roof",
        "units": G["meta"]["units"],
        "axes": G["meta"]["axes"],
        "svg": copy.deepcopy(G["meta"]["svg"]),
        "orientation": copy.deepcopy(G["meta"]["orientation"]),
        "floor": {"name": "1st floor", "level": G["levels"]["floor_to_floor"], "below": "layout.json"},
    },
    "styles": copy.deepcopy(G["styles"]),
    "levels": copy.deepcopy(G["levels"]),
}

# ------------------------------------------------------------------ rooms: the house rooms repeat; balconies and stair areas are new
HOUSE_ROOMS = ["master", "bed2", "common_bath", "lobby", "attached_bath", "kitchen", "dining_living"]
rooms = [copy.deepcopy(r) for r in G["rooms"] if r["id"] in HOUSE_ROOMS]
rooms += [
    {"id": "back_terrace", "name": "Back terrace (NW + SW)", "rects": [[-19.5, -19.5, 417, 0], [-19.5, 0, 0, 124.5]],
     "color": "#eef0e4",
     "labels": [{"t": "BACK TERRACE · 1'-7½\" clear · walled on the 2'-0\" shed edge", "at": [300, -9.75], "size": 2.6,
                 "weight": "bold"},
                {"t": "back terrace", "at": [-9.75, 24], "size": 2.2, "weight": "bold", "rot": -90}]},
    {"id": "balcony", "name": "Balcony (SE + NE)", "rects": [[48.0, 310.5, 417, 354], [417, -19.5, 460.5, 354]],
     "color": "#eef0e4",
     "labels": [{"t": "SE BALCONY · ENTRY WALK", "at": [240, 324.5], "size": 3.4, "weight": "bold"},
                {"t": "3'-7½\" clear · on the 4'-0\" ground-floor shed", "at": [240, 329], "size": 2.6},
                {"t": "NE BALCONY", "at": [436, 178], "size": 3.4, "weight": "bold", "rot": -90},
                {"t": "3'-7½\" clear", "at": [441, 178], "size": 2.6, "rot": -90}]},
    {"id": "landing", "name": "1F landing + walkway", "rects": [[-88.5, 214.5, -46.5, 357.0]], "color": "#efefee",
     "labels": [{"t": "1F LANDING", "at": [-67.5, 226], "size": 2.6, "weight": "bold"},
                {"t": "top of the ground stair", "at": [-67.5, 230], "size": 2.1}]},
    {"id": "entry_landing", "name": "Entry landing", "rects": [[-46.5, 315.0, 48.0, 357.0], [0, 310.5, 48.0, 315.0], [-46.5, 310.5, -42.0, 315.0]],
     "color": "#efefee",
     "labels": [{"t": "ENTRY LANDING", "at": [24, 326], "size": 2.6, "weight": "bold"},
                {"t": "on the ground-floor canopy", "at": [24, 330], "size": 2.1}]},
    {"id": "stair_b2", "name": "Stair to the roof (flight B2)", "rects": [B2], "color": "#efefee", "plan_only": True, "labels": []},
    {"id": "stair_well", "name": "Stair well", "rects": [M2, [-88.5, 171.0, -46.5, 214.5]], "color": "#efefee",
     "plan_only": True, "labels": []},
]
L["rooms"] = rooms

# ------------------------------------------------------------------ walls: house walls repeat; stair tower and balcony walls are new
walls = []
for w in G["walls"]:
    if w["kind"] in ("outer", "partition"):
        w = copy.deepcopy(w)
        if w["id"] == "Wall A":
            w["runs"] = "S side (1F main door off the SE balcony), outer face"
        if w["id"] == "Wall D":
            w["runs"] = "W side (stair tower outside), outer face"
        walls.append(w)
walls += [
    {"id": "S1", "kind": "stair", "rect": [-88.5, 124.5, 0, 129.0], "axis": "x", "height": MUMTY_TOP,
     "runs": "stair tower north face, Wall D to S2, up to the mumty roof (on beam BM-N)"},
    {"id": "S2", "kind": "stair", "rect": [-93.0, 124.5, -88.5, 321.0], "axis": "y", "height": MUMTY_TOP,
     "runs": "stair tower west face, up to the mumty roof (on beam BM-W and the walkway slab)"},
    {"id": "S4", "kind": "stair", "rect": [-46.5, 171.0, -42.0, 310.5], "axis": "y", "height": MUMTY_TOP,
     "heights": [[279.0, 310.5, 132]],
     "runs": "stair tower centre: flight B2 | flight C2, walkway (on beam BM-C); under the roof walk at the south end"},
    {"id": "BW-SE", "kind": "outer", "rect": [48.0, 354, 460.5, 358.5], "axis": "x", "height": 36,
     "runs": "SE balcony wall, on the ground-floor shed edge"},
    {"id": "BW-NE", "kind": "outer", "rect": [460.5, -24, 465, 358.5], "axis": "y", "height": 36,
     "runs": "NE balcony wall, on the ground-floor shed edge"},
    {"id": "BW-NW", "kind": "outer", "rect": [-24, -24, 460.5, -19.5], "axis": "x", "height": 36,
     "runs": "back terrace wall behind the bedrooms, on the NW shed edge"},
    {"id": "BW-SW", "kind": "outer", "rect": [-24, -19.5, -19.5, 124.5], "axis": "y", "height": 36,
     "runs": "back terrace wall, on the SW shed edge, to the stair tower"},
]
L["walls"] = walls

# ------------------------------------------------------------------ room walls: one name per wall, prefixed 1
SIDE_TEXT = {
    "MB-N": ["back terrace"], "B2-N": ["back terrace"], "CB-N": ["back terrace"],
    "MB-W": ["back terrace (SW), stair tower"], "AB-W": ["stair tower (flight B2)"], "KT-W": ["stair tower (flight B2)"],
    "KT-S": ["entry landing, SE balcony"], "DL-S": ["SE balcony"], "DL-E": ["NE balcony"], "B2-E": ["NE balcony"],
}
rws = []
for rw in G["room_walls"]:
    if rw["wall"] not in {w["id"] for w in walls} or rw["wall"].startswith("S"):
        continue
    rw = copy.deepcopy(rw)
    if rw["id"] in SIDE_TEXT:
        rw["sides"][1] = SIDE_TEXT[rw["id"]]
    rw["id"] = P + rw["id"]
    rws.append(rw)
rws += [
    {"id": P + "ST-N", "room": "Staircase", "side": "N", "wall": "S1", "face": [-88.5, 129.0, 0, 129.0],
     "sides": [["Staircase (landing M2)"], ["outside"]], "label": {"mode": "band", "at": -24}},
    {"id": P + "ST-W", "room": "Staircase", "side": "W", "wall": "S2", "face": [-88.5, 129.0, -88.5, 321.0],
     "sides": [["Staircase (C2), 1F landing, walkway"], ["outside"]], "label": {"mode": "band", "at": 300}},
    {"id": P + "ST-C", "room": "Staircase", "side": "W", "wall": "S4", "face": [-42.0, 171.0, -42.0, 310.5],
     "sides": [["Staircase (flight B2)"], ["stair well, 1F landing, walkway"]], "label": {"mode": "band", "at": 286}},
    {"id": P + "BL-S", "room": "Balcony", "side": "S", "wall": "BW-SE", "face": [48.0, 354, 460.5, 354],
     "sides": [["SE balcony"], ["outside"]], "label": {"mode": "band", "at": 110}},
    {"id": P + "BL-E", "room": "Balcony", "side": "E", "wall": "BW-NE", "face": [460.5, -19.5, 460.5, 354],
     "sides": [["NE balcony"], ["outside"]], "label": {"mode": "band", "at": 300}},
    {"id": P + "BT-N", "room": "Back terrace", "side": "N", "wall": "BW-NW", "face": [-19.5, -19.5, 460.5, -19.5],
     "sides": [["Back terrace", "NE balcony"], ["outside"]], "label": {"mode": "band", "at": 140}},
    {"id": P + "BT-W", "room": "Back terrace", "side": "W", "wall": "BW-SW", "face": [-19.5, -19.5, -19.5, 124.5],
     "sides": [["Back terrace"], ["outside"]], "label": {"mode": "band", "at": 62}},
]
L["room_walls"] = rws

# ------------------------------------------------------------------ openings
ops = []
for op in G["openings"]:
    if op["id"] in ("D5", "D6", "E3", "W4"):
        continue
    op = copy.deepcopy(op)
    if op["id"] == "MD":
        op["room"] = "Living (1F main door)"
        op["position"] = "0'-6\" from Wall B, off the SE balcony"
    if op["id"] == "E1":
        op["sill"] = 96
        op["position"] = "into the stair tower; 8'-0\" sill so it clears the B2 treads and landing M2"
    ops.append(op)
ops += [
    {"id": "D7", "type": "door", "wall": "Wall B", "span": [63, 99], "height": 84, "sill": 0,
     "room": "Bedroom 2 → NE balcony", "position": "glazed, where the ground floor has W4; opens out",
     "swing": {"hinge": [417, 99], "leaf": [453, 99], "closed": [417, 63], "sweep": 1}},
    {"id": "D8", "type": "door", "wall": None, "walls": "MT-E", "span": [279.0, 309.0], "height": 84, "sill": 0,
     "room": "Mumty → roof terrace", "position": "east wall of the mumty, from the roof walk W2"},
]
L["openings"] = ops

# ------------------------------------------------------------------ furniture: the same as the ground floor, inside the house
L["furniture"] = [copy.deepcopy(f) for f in G["furniture"] if f["id"] not in ("wm", "ext_wc")]

# ------------------------------------------------------------------ stair: second run to the roof (risers counted from this floor)
L["stair"] = {
    "width": G["stair"]["width"],
    "region": copy.deepcopy(G["stair"]["region"]),
    "region_note": "stair tower, 1F landing, walkway and entry landing over the ground-floor stair block; the mumty covers the tower",
    "flights": [
        {"id": "C", "rect": [-88.5, 166.5, -46.5, 214.5], "up": "S", "treads": 4, "start": -5, "plan_only": True,
         "note": "ground-floor flight C arriving at this level (built by layout.json)"},
        {"id": "B2", "rect": B2, "up": "N", "treads": 12, "start": 0},
        {"id": "C2", "rect": C2, "up": "S", "treads": 9, "start": 13, "upper": True},
    ],
    "landings": [
        {"id": "M2", "rect": M2, "riser": 13, "upper": True},
        {"id": "T2", "rect": T2, "riser": 23, "upper": True},
        {"id": "W2", "rect": W2, "riser": 23, "upper": True},
    ],
    "slabs": [
        {"id": "W2-E", "name": "roof walk under the mumty's east wall, past the house line", "rect": [0, 310.5, 9, 321.0],
         "z": [132, 137]},
        {"id": "BM-N", "name": "beam carrying S1 over the open back of the mid landing", "rect": [-93.0, 124.5, 0, 129.0],
         "z": [-5, 0]},
        {"id": "BM-W", "name": "beam carrying S2 over the mid-landing and flight C railings", "rect": [-93.0, 129.0, -88.5, 256.5],
         "z": [-5, 0]},
        {"id": "BM-C", "name": "beam carrying S4 over flight C's east railing", "rect": [-46.5, 166.5, -42.0, 256.5],
         "z": [-5, 0]},
        {"id": "PR-1", "name": "pier at the S1 / S2 corner, on the ground-floor walls", "rect": [-93.0, 124.5, -88.5, 129.0],
         "z": [102 - 137, -5]},
        {"id": "PR-2", "name": "newel pier between flights B and C, on S4", "rect": [-46.5, 166.5, -42.0, 171.0],
         "z": [96 - 137, -5]},
    ],
}
L["railings"] = [
    {"id": "R13", "name": "roof walk W2, north edge over the B2 well", "from": [-42.0, 281.25, 137.0],
     "to": [0.0, 281.25, 137.0], "height": 36},
]
L["columns"] = []

# ------------------------------------------------------------------ roof: sheds as on the ground floor, parapet on their edges, mumty
z_par = [137, 173]
L["terrace"] = {
    "slab": {"rect": [0, 0, HX, HY], "z": [132, 137]},
    "sheds": [
        {"id": "SH1-SE", "faces": "SE", "wall": "Wall A", "rect": [9, 310.5, HX, 358.5],
         "note": "over the SE balcony and the entry landing, from the mumty", "label_at": [240, 338.5]},
        {"id": "SH1-NE", "faces": "NE", "wall": "Wall B", "rect": [HX, -24, 465, 358.5],
         "note": "over the NE balcony, wraps both corners", "label_at": [449, 280]},
        {"id": "SH1-NW", "faces": "NW", "wall": "Wall C", "rect": [-24, -24, HX, 0],
         "note": "over the back terrace, wraps the west corner", "label_at": [110, -9.75]},
        {"id": "SH1-SW", "faces": "SW", "wall": "Wall D", "rect": [-24, 0, 0, 124.5],
         "note": "over the back terrace, house corner to the stair tower", "label_at": [-9.75, 80]},
    ],
    "parapets": [
        {"id": "PT1-NW", "rect": [-24, -24, 465, -19.5], "z": z_par},
        {"id": "PT1-NE", "rect": [460.5, -19.5, 465, 358.5], "z": z_par},
        {"id": "PT1-SE", "rect": [9, 354, 460.5, 358.5], "z": z_par},
        {"id": "PT1-SW", "rect": [-24, -19.5, -19.5, 124.5], "z": z_par},
        {"id": "PT1-S", "rect": [9, 321.0, 13.5, 354], "z": z_par},
    ],
    "parapet_note": "It closes against the mumty at the stair tower; PT1-S guards the roof edge beside the mumty.",
    "mumty": {
        "name": "stair headroom room on the roof",
        "z": [137, MUMTY_TOP],
        "walls": [{"id": "MT-E", "rect": [0, 124.5, 9, 321.0], "axis": "y", "door": "D8"},
                  {"id": "MT-S", "rect": [-88.5, 316.5, 0, 321.0], "axis": "x"}],
        "roof": {"rect": [-97.5, 120.0, 13.5, 325.5], "z": [MUMTY_TOP, MUMTY_TOP + 5]},
        "note": "S1 and S2 rise to the mumty roof as its north and west walls",
    },
}

# ------------------------------------------------------------------ junctions: house ones repeat (prefixed 1), plus tower and balcony corners
J = []
for j in G["junctions"]:
    x1, y1, x2, y2 = j["rect"]
    if not (inside(x1, y1) and inside(x2, y2)):
        continue
    j = copy.deepcopy(j)
    j["id"] = P + j["id"]
    j["rooms"] = ["Entry landing" if r == "Staircase" else r for r in j["rooms"]]
    J.append(j)
J += [
    {"id": P + "J21", "rect": [-93.0, 124.5, -88.5, 129.0], "walls": ["S1", "S2"], "rooms": ["Staircase"]},
    {"id": P + "J22", "rect": [460.5, -24, 465, -19.5], "walls": ["BW-NW", "BW-NE"], "rooms": ["Balcony", "Back terrace"]},
    {"id": P + "J24", "rect": [-24, -24, -19.5, -19.5], "walls": ["BW-NW", "BW-SW"], "rooms": ["Back terrace"]},
    {"id": P + "J23", "rect": [460.5, 354, 465, 358.5], "walls": ["BW-SE", "BW-NE"], "rooms": ["Balcony"]},
]
L["junctions"] = J

# ------------------------------------------------------------------ annotations: room dimensions repeat; outside chains and stair notes
A = G["annotations"]
def dim_inside(d):
    if d.get("style") in ("chain", "overall"):
        return False
    pts = [(d["a"], d["at"]), (d["b"], d["at"])] if d["o"] == "h" else [(d["at"], d["a"]), (d["at"], d["b"])]
    return all(inside(x, y) for x, y in pts)

dims = [copy.deepcopy(d) for d in A["dims"] if dim_inside(d)]
for d in A["dims"]:
    if d.get("style") in ("chain", "overall"):
        d = copy.deepcopy(d)
        d["label"] = (d["label"].replace("S2 19'-4½\" · stair block overall (N-S)", "19'-4½\" stair tower + walkway (N-S)")
                      .replace("S3 11'-9\" · stair block overall (E-W)", "11'-9\" stair block overall (E-W)"))
        dims.append(d)
dims += [
    {"o": "v", "a": 310.5, "b": 354, "at": 300, "label": "3'-7½\"", "style": "room", "size": 2.6},
    {"o": "h", "a": 417, "b": 460.5, "at": 214, "label": "3'-7½\"", "style": "room", "size": 2.6},
    {"o": "v", "a": 129.0, "b": 171.0, "at": -82, "label": "3'-6\"", "style": "upper", "size": 2.2},
]
texts = [copy.deepcopy(t) for t in A["texts"] if inside(*t["at"]) and not t["t"].startswith(("2BHK PLAN", "1 unit"))]
texts += [
    {"t": "FLIGHT B2 · 12 treads · 3'-6\" wide · UP to the roof", "at": [-13.0, 243], "size": 2.4, "rot": -90},
    {"t": "UP", "at": [-21.0, 322], "size": 3.2, "weight": "bold", "color": "#a9533f"},
    {"t": "DN · flight C", "at": [-67.5, 196.5], "size": 2.4, "weight": "bold", "color": "#a9533f"},
    {"t": "to ground", "at": [-67.5, 208.5], "size": 2.1},
    {"t": "WALKWAY over the store", "at": [-76.0, 290], "size": 2.4, "weight": "bold", "rot": -90},
    {"t": "to the entry landing and B2", "at": [-70.0, 290], "size": 2.1, "rot": -90},
    {"t": "C2 9 treads + T2 above (to the roof)", "at": [-55.0, 262], "size": 2.0, "color": UPPER, "rot": -90},
    {"t": f"M2 landing above · +{fi(13 * R)}", "at": [-30.0, 141], "size": 2.3, "color": UPPER},
    {"t": f"roof walk W2 above · +{fi(23 * R)}", "at": [-35.0, 297], "size": 2.0, "color": UPPER, "rot": -90},
    {"t": "→ SE balcony to the 1F main door", "at": [24, 334], "size": 2.1, "color": "#a9533f"},
    {"t": "STAIR TO THE ROOF · 13 + 10 risers × 5 15/16\" · treads 1'-0\"", "at": [-70.0, 86.5], "size": 2.9,
     "weight": "bold"},
    {"t": f"B2 over flight B · M2 +{fi(13 * R)} · C2 · T2 + roof walk",
     "at": [-70.0, 92.0], "size": 2.6},
    {"t": "MUMTY above the roof: S1, S2, MT-E, MT-S, door D8 onto the roof", "at": [-70.0, 112.0], "size": 2.5,
     "color": UPPER},
    {"t": "D7", "at": [421, 59], "size": 2.6, "color": "#a9533f"},
    {"t": "1ST FLOOR PLAN · independent 2BHK over the ground floor", "at": [410, 456], "size": 4.5, "weight": "bold",
     "anchor": "end"},
    {"t": "1 unit = 1 inch · origin at NW outer corner of house · heights from the 1st floor (+11'-5\")",
     "at": [410, 462], "size": 3, "color": "#666", "anchor": "end"},
]
lines = [copy.deepcopy(ln) for ln in A["lines"] if ln.get("style") != "upper"]
paths = [
    {"d": "M-21.0,316 V181", "stroke": "#a9533f", "sw": 0.35},
    {"d": "M-23.5,186.5 L-21.0,181 L-18.5,186.5", "stroke": "#a9533f", "sw": 0.35},
    {"d": "M-67.5,240 V345 H378 V314", "stroke": "#a9533f", "sw": 0.35},
    {"d": "M375.5,319.5 L378,314 L380.5,319.5", "stroke": "#a9533f", "sw": 0.35},
]
L["annotations"] = {"dims": dims, "texts": texts, "lines": lines, "paths": paths,
                    "circles": copy.deepcopy(A["circles"]), "compass": copy.deepcopy(A["compass"])}

# ------------------------------------------------------------------ legend text
lv = G["levels"]
L["legend"] = {
    "summary": [
        ["Level", f"1st floor +{fi(lv['floor_to_floor'])} above ground · ceiling {fi(lv['ceiling'])} · "
                  f"roof top +{fi(2 * lv['floor_to_floor'])} above ground"],
        ["Unit", "independent 2BHK on the ground-floor walls: the same rooms, kitchen over kitchen, baths over baths"],
        ["Entry", "ground stair to the 1F landing → walkway over the store → entry landing → SE balcony → main door MD "
                  "into the living room"],
        ["Balconies", "4'-0\" on the SE and NE sides (3'-7½\" clear inside 4½\" × 3'-0\" walls), on the ground-floor sheds; "
                      "the SE one is also the entry walk"],
        ["Back terrace", "2'-0\" on the NW and SW sides behind the bedrooms, walled on the shed edge (1'-7½\" clear) · "
                         "joins the NE balcony"],
        ["Bedroom 2", "door D7 (3'-0\", glazed) onto the NE balcony where the ground floor has window W4"],
        ["Stair to roof", f"B2 12 treads over flight B · M2 +{fi(13 * R)} · C2 9 treads back over the walkway · "
                          f"T2 + roof walk W2 · 3'-6\" wide · headroom ≥ {fi(head_min)}"],
        ["Mumty", f"S1 and S2 rise to a mumty roof {fi(MUMTY_TOP - 137)} above the roof · door D8 onto the roof"],
        ["Roof", "5\" slab with sheds as on the ground floor (4'-0\" SE + NE, 2'-0\" NW + SW) · "
                 "terrace parapet 4½\" × 3'-0\" on the shed edges"],
    ],
    "wall_notes": [
        "S1, S2, S4: stair tower walls, 4½\", up to the mumty roof; S4 drops to the roof slab under the roof walk.",
        "BW-SE, BW-NE, BW-NW, BW-SW: balcony and back-terrace walls on the ground-floor shed edges, 3'-0\" high.",
    ] + G["legend"]["wall_notes"][1:],
    "room_wall_notes": G["legend"]["room_wall_notes"] + [
        "Names start with 1 on this floor (1MB-N is the 1st-floor master bedroom's north wall)."],
    "assumptions": [
        "Walls stacked on the ground-floor walls; rooms, doors and windows repeat the ground floor except D7 and E1.",
        "Attached-bath exhaust E1 at an 8'-0\" sill so it clears the B2 treads; it opens into the stair tower.",
        "Stair tower walls carried on beams BM-N, BM-W, BM-C at this level and piers PR-1, PR-2, so the ground stair "
        "keeps its railings.",
        "Balconies and roof sheds are cantilevers with walls on their edges: slab and edge beams by the structural engineer.",
        "The ground floor's terrace parapets are left out once this floor is built; the balcony and back-terrace walls "
        "stand on the same shed edges instead.",
    ],
}

with open(OUT, "w", encoding="utf-8") as f:
    f.write(json.dumps(L, ensure_ascii=False, indent=1))
print("wrote", OUT, f"(headroom B2/B {fi(head_B)}, C2/C {fi(head_C)}, M2/M {fi(head_M)})")
