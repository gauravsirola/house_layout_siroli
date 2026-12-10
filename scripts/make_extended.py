"""Derive the "extended" option: the house 2'-0" deeper (25'-10½" -> 27'-10½" N-S), the extra depth going to
the kitchen and the dining + living room. Every other room keeps its size.

Writes extended/layout_extended.json from layout.json; build it with
  python scripts/build_all.py --layout extended/layout_extended.json --out-dir extended --name 2bhk_extended
This file is derived: change layout.json or this script, then re-run both commands.

Rules (plan y grows south, inches):
- stays: everything north of y = 245 (bedrooms, baths, lobby, P4/P7/P8, sofa, coffee table, fridge, the
  open end of P6, so O2 stays 5'-9" and the fridge stays 3'-3" from KT-E);
- moves 2'-0" south: everything south of y = 245 (Wall A and what stands on it: hob counter, pooja, TV unit,
  main door, windows), the dining table (it keeps 3'-6" to DL-S) and the whole stair block (flight A runs
  along Wall A, so the stair moves as one piece and keeps its risers);
- stretches: walls B, D and P6, the K1 counter, the kitchen and the dining + living room (they cross y = 245).
"""
import copy, json, math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layoutlib import ROOT, load, fi

DY, YS = 24.0, 245.0
OUT = os.path.join(ROOT, "extended", "layout_extended.json")
L = copy.deepcopy(load(os.path.join(ROOT, "layout.json")))

def yH(y):                      # house rule: south of the stretch line moves
    return y + DY if y >= YS else y
def yS(y):                      # moves with Wall A
    return y + DY
def rect(r, f):
    x1, y1, x2, y2 = r
    return [x1, f(y1), x2, f(y2)]
def path(d, f):                 # absolute M/L x,y pairs, H x, V y
    out = []
    for cmd, args in re.findall(r"([MLHV])\s*([^MLHV]*)", d):
        nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", args)]
        if cmd in "ML":
            nums = [v if i % 2 == 0 else f(v) for i, v in enumerate(nums)]
        elif cmd == "V":
            nums = [f(v) for v in nums]
        out.append(cmd + ",".join(f"{v:g}" for v in nums))
    return " ".join(out)

STAIR_WALLS = {w["id"] for w in L["walls"] if w["kind"] == "stair"}
STAIR_ROOMS = {"ext_wc", "store", "stair_column", "flight_a"}
STAIR_N = 124.5                                   # stair block's north end; it moves to 148.5

# ------------------------------------------------------------------ walls, rooms, room walls, junctions
for w in L["walls"]:
    f = yS if w["id"] in STAIR_WALLS else yH
    w["rect"] = rect(w["rect"], f)
    if w["axis"] == "y" and "heights" in w:       # height changes along a N-S wall
        w["heights"] = [[f(a), f(b), h] for a, b, h in w["heights"]]
for rm in L["rooms"]:
    f = yS if rm["id"] in STAIR_ROOMS else yH
    rm["rects"] = [rect(r, f) for r in rm["rects"]]
    for t in rm.get("labels", []):
        t["at"][1] = f(t["at"][1])
WB = {w["id"]: w for w in L["walls"]}
for rw in L["room_walls"]:
    f = yS if rw["wall"] in STAIR_WALLS else yH
    x1, y1, x2, y2 = rw["face"]
    rw["face"] = [x1, f(y1), x2, f(y2)]
    if WB[rw["wall"]]["axis"] == "y":
        rw["label"]["at"] = f(rw["label"]["at"])
for j in L["junctions"]:
    f = yS if set(j["walls"]) & STAIR_WALLS else yH
    j["rect"] = rect(j["rect"], f)

# ------------------------------------------------------------------ openings
for op in L["openings"]:
    f = yS if op.get("wall") in STAIR_WALLS else yH
    if op.get("wall") and WB[op["wall"]]["axis"] == "y":
        op["span"] = [f(v) for v in op["span"]]
    if op.get("swing"):
        for k in ("hinge", "leaf", "closed"):
            op["swing"][k][1] = f(op["swing"][k][1])
OP = {o["id"]: o for o in L["openings"]}
a, b = 157.5, yH(301.5)                           # living window W3 stays centred on the longer DL-E
OP["W3"]["span"] = [(a + b) / 2 - 30, (a + b) / 2 + 30]
OP["W3"]["position"] = f"centred, {fi((b - a - 60) / 2)} each side"
# attached-bath exhaust E1: it now opens under the mid landing (soffit 8'-6¼"), not under flight B (about 6'-11"),
# so a 10" × 10" exhaust goes as high as it can: 7'-4" sill, top 8'-2", 4" under the landing for the lintel and the louver
e1 = OP["E1"]; mid = (e1["span"][0] + e1["span"][1]) / 2
e1.update(span=[mid - 5, mid + 5], sill=88, height=10,
          position="10\" × 10\" as high as it goes: top 8'-2\", about 4\" under the mid landing outside (soffit 8'-6¼\")")

# ------------------------------------------------------------------ furniture
def move_part(p, f):
    if "rect" in p:
        p["rect"] = rect(p["rect"], f)
    if "c" in p:
        p["c"][1] = f(p["c"][1])
    if "pts" in p:
        p["pts"] = [[x, f(y)] for x, y in p["pts"]]
    if "d" in p:
        p["d"] = path(p["d"], f)
for fu in L["furniture"]:
    if fu["id"] == "k1_sink_counter":             # the counter runs on to Wall A; the sink stays by P8
        fu["parts"][0]["rect"] = rect(fu["parts"][0]["rect"], yH)
        y1, y2 = fu["parts"][1]["rect"][3], fu["parts"][0]["rect"][3]
        for t in fu["labels"]:
            if t.get("rot"):
                t["at"][1] = (y1 + y2) / 2
            t["t"] = t["t"].replace("6'-7½\" × 2'-0\"", f"{fi(y2 - fu['parts'][0]['rect'][1])} × 2'-0\"")
        continue
    f = yS if fu["id"] in ("dining_table", "wm", "ext_wc") else yH
    for p in fu["parts"]:
        move_part(p, f)
    for t in fu.get("labels", []):
        t["at"][1] = f(t["at"][1])

# ------------------------------------------------------------------ dining table: a 6-seater, round ø5'-0", for this option.
# It keeps 3'-6" to DL-S (Wall A) and to KT-E (P6), the distances set for the 4-seater.
WALL_A_IN = yH(301.5)                              # inner face of Wall A
KTE_X = 156.0                                      # dining face of P6 (KT-E)
TBL = [f for f in L["furniture"] if f["id"] == "dining_table"][0]
TR6 = 30.0
TC6 = [KTE_X + 42 + TR6, WALL_A_IN - 42 - TR6]
chair_proto = dict(TBL["parts"][1])
TBL["parts"] = [dict(TBL["parts"][0], c=TC6, r=TR6)]
for ang in (30, 90, 150, 210, 270, 330):           # chair centres 10" out from the table edge
    cx_c = TC6[0] + (TR6 + 10) * math.cos(math.radians(ang)); cy_c = TC6[1] + (TR6 + 10) * math.sin(math.radians(ang))
    TBL["parts"].append(dict(chair_proto, rect=[round(cx_c - 8, 3), round(cy_c - 8, 3), round(cx_c + 8, 3), round(cy_c + 8, 3)]))
TBL["labels"] = [{"t": "TABLE ø5'-0\"", "at": [TC6[0], TC6[1] - 2], "size": 3, "weight": "bold"},
                 {"t": "round, 6 seats", "at": [TC6[0], TC6[1] + 2.5], "size": 2.7}]

# ------------------------------------------------------------------ TV unit 1'-0" toward Wall D (SW), so its side is not right at the
# main door: 1'-6" clear of the door opening instead of 0'-6"
TV_SHIFT = 12.0
TV = [f for f in L["furniture"] if f["id"] == "tv_living"][0]
for p_ in TV["parts"]:
    p_["rect"][0] -= TV_SHIFT; p_["rect"][2] -= TV_SHIFT
for t in TV["labels"]:
    t["at"][0] -= TV_SHIFT
TV_E = TV["parts"][0]["rect"][2]
MD_W = [o for o in L["openings"] if o["id"] == "MD"][0]["span"][0]

# ------------------------------------------------------------------ stair, railings, columns
for k in ("flights", "landings", "slabs"):
    for it in L["stair"][k]:
        it["rect"] = rect(it["rect"], yS)
L["stair"]["region"] = [rect(r, yS) for r in L["stair"].get("region", [])]
for r in L["railings"]:
    r["from"][1] = yS(r["from"][1]); r["to"][1] = yS(r["to"][1])
for c in L["columns"]:
    c["rect"] = rect(c["rect"], yS)

# ------------------------------------------------------------------ roof: slab and NE/SE sheds follow the house; SW shed runs to the stair
T = L["terrace"]
T["slab"]["rect"] = rect(T["slab"]["rect"], yH)
for sh in T["sheds"]:
    sh["rect"] = rect(sh["rect"], yH)
    if sh["id"] == "SH-SW":
        sh["rect"][3] = yS(STAIR_N)
for p in T["parapets"]:
    if p["id"] == "PT-SW":
        p["rect"][3] = yS(STAIR_N)
    elif p["id"] == "PT-ST1":
        p["rect"] = rect(p["rect"], yS)
    elif p["id"] == "PT-ST2":
        p["rect"] = [p["rect"][0], yS(p["rect"][1]), p["rect"][2], yH(p["rect"][3])]
    else:
        p["rect"] = rect(p["rect"], yH)

# ------------------------------------------------------------------ annotations
A = L["annotations"]
TABLE = [f for f in L["furniture"] if f["id"] == "dining_table"][0]["parts"][0]
tcx, tcy = TABLE["c"]; tr = TABLE["r"]            # already moved
dims = []
TABLE_DIMS = ("to MB-S / B2-S line", "to DL-S", "to KT-E")
for d in A["dims"]:
    if d["label"].endswith("table to coffee table"):
        continue                                  # redrawn below as a diagonal
    if d["label"].endswith(TABLE_DIMS):            # the table's own distances: set from the new table below
        dims.append(d); continue
    old = abs(d["b"] - d["a"])
    if d["o"] == "v":
        if -100 < d["at"] < 0:                    # inside the stair block
            d["a"], d["b"] = yS(d["a"]), yS(d["b"])
        elif d["at"] < -150:                      # west chains: house rows, and the stair's ends
            m = lambda y: yS(y) if y in (STAIR_N, 357.0) else yH(y)
            d["a"], d["b"] = m(d["a"]), m(d["b"])
        else:
            d["a"], d["b"] = yH(d["a"]), yH(d["b"])
    else:
        d["at"] = yH(d["at"])
        if "ext" in d:
            d["ext"] = yH(d["ext"])
    new = abs(d["b"] - d["a"])
    if abs(new - old) > 0.01 and d["label"].startswith(fi(old)):
        d["label"] = fi(new) + d["label"][len(fi(old)):]
    dims.append(d)
for d in dims:                                    # the table's distances to the walls round it
    if d["label"].endswith("to MB-S / B2-S line"):
        d.update(at=tcx, a=157.5, b=tcy - tr)
    elif d["label"].endswith("to DL-S"):
        d.update(at=tcx, a=tcy + tr, b=WALL_A_IN)
    elif d["label"].endswith("to KT-E"):
        d.update(at=tcy, a=KTE_X, b=tcx - tr)
    else:
        continue
    d["label"] = f"{fi(abs(d['b'] - d['a']))} {d['label'].split(' ', 1)[1]}"
A["dims"] = dims
A["dims"].append({"o": "h", "a": TV_E, "b": MD_W, "at": WALL_A_IN - 9, "label": fi(MD_W - TV_E), "style": "clear", "size": 2.4})
for t in A["texts"]:
    t["at"][1] = (yS if t["at"][0] < 0 else yH)(t["at"][1])
for ln in A["lines"]:
    f = yS if max(x for x, _ in ln["pts"]) <= 0 else yH
    ln["pts"] = [[x, f(y)] for x, y in ln["pts"]]
for p in A["paths"]:
    p["d"] = path(p["d"], yS)                     # the stair's way-up arrow
for c in A["circles"]:                            # the chair zone: chairs pulled out 2'-0"
    c["c"] = [tcx, tcy]; c["r"] = tr + 24
for t in A["texts"]:
    if t["t"].startswith("chairs ø"):
        t["t"] = f"chairs ø{fi(2 * (tr + 24))}"; t["at"] = [tcx + 18, tcy + tr + 21]
# pooja (its NE corner) to the table edge
px_, py_ = 192, WALL_A_IN - 12
vx, vy = px_ - tcx, py_ - tcy; dist = math.hypot(vx, vy)
qx, qy = tcx + tr * vx / dist, tcy + tr * vy / dist
for ln in A["lines"]:
    if ln["pts"][0][0] == px_ and ln.get("style") == "clear":
        ln["pts"] = [[px_, py_], [round(qx, 3), round(qy, 3)]]
for t in A["texts"]:
    if "pooja to table" in t["t"]:
        t["t"] = f"{fi(dist - tr)} pooja to table"
        t["at"] = [round((px_ + qx) / 2 - 2.5, 3), round((py_ + qy) / 2, 3)]
        t["rot"] = round(math.degrees(math.atan2(qy - py_, qx - px_)), 3)
A["compass"]["at"][1] = yH(A["compass"]["at"][1])
# store door D6 2'-0" toward NW (plan north), leaving 4'-0" of wall between it and S3 for the washing machine
D6_SHIFT = 24.0
d6 = OP["D6"]
d6["span"] = [v - D6_SHIFT for v in d6["span"]]
for k in ("hinge", "leaf", "closed"):
    d6["swing"][k][1] -= D6_SHIFT
STORE_S = [w for w in L["walls"] if w["id"] == "S3"][0]["rect"][1]                  # store's south wall, inner face
d6["position"] = f"west face, {fi(STORE_S - d6['span'][1])} from the south-west corner (washing-machine space), opens out"
for d in A["dims"]:
    if d["at"] == -80 and d["label"].endswith("S5 to D6"):
        d["b"] = d6["span"][0]; d["label"] = f"{fi(d['b'] - d['a'])} S5 to D6"
    elif d["at"] == -80 and d["label"].startswith("D6"):
        d["a"], d["b"] = d6["span"]
    elif d["at"] == -80 and d["b"] == STORE_S:
        d["a"] = d6["span"][1]; d["label"] = f"{fi(d['b'] - d['a'])} for WM"
for t in A["texts"]:
    if t["t"] == "D6":
        t["at"][1] = (d6["span"][0] + d6["span"][1]) / 2

# 3D: E1's height above the floor, marked on the outside of Wall D (under the mid landing)
e1_ = OP["E1"]
L["marks3d"] = [{"at": [-2, (e1_["span"][0] + e1_["span"][1]) / 2], "z": [0, e1_["sill"], e1_["sill"] + e1_["height"]],
                 "tick": [-8, 0],
                 "label": f"E1 exhaust: bottom {fi(e1_['sill'])}, top {fi(e1_["sill"] + e1_["height"])} above ground"}]
# E1 is too short on plan for its in-symbol label: name it just outside Wall D
e1 = OP["E1"]
A["texts"].append({"t": f"E1 10\" × 10\" · sill {fi(e1['sill'])}", "at": [-3.5, (e1["span"][0] + e1["span"][1]) / 2],
                   "size": 2.0, "weight": "bold", "color": "#1f5a85", "rot": -90})
# table to coffee table: nearest corner of the coffee table, as a diagonal like the pooja one
cx_, cy_ = 306, 232.5
vx, vy = cx_ - tcx, cy_ - tcy; dist = math.hypot(vx, vy)
qx, qy = tcx + tr * vx / dist, tcy + tr * vy / dist
A["lines"].append({"pts": [[round(qx, 3), round(qy, 3)], [cx_, cy_]], "style": "clear"})
A["texts"].append({"t": f"{fi(dist - tr)} table to coffee table", "at": [round((qx + cx_) / 2, 3), round((qy + cy_) / 2 - 2.5, 3)],
                   "size": 2.7, "weight": "bold", "color": "#3c7d77",
                   "rot": round(math.degrees(math.atan2(cy_ - qy, cx_ - qx)), 3)})

# ------------------------------------------------------------------ titles, room sizes, legend text
depth = yH(310.5)
L["meta"]["title"] = f"2BHK EXTENDED · {fi(depth)} deep (kitchen + living +2'-0\")"
L["meta"]["legend_title"] = f"2BHK extended · {fi(depth)} deep · dog-leg stair on Wall D"
L["meta"].pop("upper_floors", None)
L["meta"]["svg"]["viewBox"][3] += DY
for t in A["texts"]:
    if t["t"].startswith("2BHK PLAN LAYOUT"):
        t["t"] = L["meta"]["title"]

def room_area(x1, y1, x2, y2):
    return (x2 - x1) * (y2 - y1) / 144
kit = room_area(9, 222, 151.5, yH(301.5)) + room_area(103.5, 157.5, 151.5, 222)
REPL = {
    "kitchen": [("× 6'-7½\" + arm", "× 8'-7½\" + arm"), ("100 sq ft", f"{kit:.0f} sq ft")],
    "dining_living": [("11'-0\" × 12'-0\"", "11'-0\" × 14'-0\""), ("132 sq ft", "154 sq ft"),
                      ("10'-0\" × 12'-0\"", "10'-0\" × 14'-0\""), ("120 sq ft", "140 sq ft")],
}
for rm in L["rooms"]:
    for t in rm.get("labels", []):
        for a_, b_ in REPL.get(rm["id"], []):
            t["t"] = t["t"].replace(a_, b_)

house = 417 * depth / 144
summ = dict(L["legend"]["summary"])
def sub(key, a_, b_):
    assert a_ in summ[key], (key, a_)
    summ[key] = summ[key].replace(a_, b_)
sub("Built-up", "house 899 + stair block 166 = 1065 sq ft", f"house {house:.0f} + stair block 166 = {house + 166:.0f} sq ft")
sub("Living", "10'-0\" × 12'-0\"", "10'-0\" × 14'-0\"")
sub("Living", "TV unit 4'-6\"", f"TV unit 4'-6\", {fi(MD_W - TV_E)} clear of the main door")
sub("Dining", "11'-0\" × 12'-0\"", "11'-0\" × 14'-0\"")
sub("Dining", "round table ø4'-0\", 4 seats", "round table ø5'-0\", 6 seats")
sub("Dining", "4'-6\" to the MB-S / B2-S line", f"{fi(tcy - tr - 157.5)} to the MB-S / B2-S line")
sub("Kitchen", "L, 100 sq ft", f"L, {kit:.0f} sq ft")
sub("Kitchen", "P6 6'-3\" screens the hob", "P6 8'-3\" screens the hob")
sub("Stair block", "starts 10'-4½\" from the NW corner", "starts 12'-4½\" from the NW corner")
sub("Store", "washing machine · door D6", "washing machine with 4'-0\" of wall by S3 · door D6")
sub("Attached bath", "exhaust E1 into the space under the stair", "exhaust E1 10\" × 10\" at a 7'-4\" sill, under the mid landing")
summ["1st floor"] = "not drawn for this option yet (the main layout has layout_floor1.json)"
L["legend"]["assumptions"] = [("Table ø5'-0\", 6 seats; chair zone ø9'-0\" with chairs pulled out 2'-0\"."
                               if s_.startswith("Table ø4'-0\"") else s_) for s_ in L["legend"]["assumptions"]]
L["legend"]["assumptions"] = [("Exhausts E2 (2'-0\" wide) and E3 (1'-6\"): 1'-6\" high at a 5'-6\" sill. E1 10\" × 10\" at a 7'-4\" "
                               "sill, top 8'-2\", about 4\" under the mid landing outside."
                               if s_.startswith("Exhausts E1, E2") else s_) for s_ in L["legend"]["assumptions"]]
L["legend"]["summary"] = [[k, v] for k, v in summ.items()]
L["legend"]["assumptions"].insert(0, f"Extended option: the house is 2'-0\" deeper ({fi(depth)}). The kitchen and the dining + "
                                     "living room take it; bedrooms, baths and lobby are unchanged. Wall A with all on it, the "
                                     "dining table and the stair block sit 2'-0\" further south.")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(json.dumps(L, ensure_ascii=False, indent=1))
print("wrote", OUT, f"· house {fi(depth)} deep, {house:.0f} sq ft · kitchen {kit:.0f} sq ft")
