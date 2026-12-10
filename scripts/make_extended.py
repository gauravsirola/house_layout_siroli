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
OP["E1"]["position"] = "into the open space under the mid landing (soffit about 8'-6\" here)"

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

# ------------------------------------------------------------------ stair, railings, columns
for k in ("flights", "landings", "slabs"):
    for it in L["stair"][k]:
        it["rect"] = rect(it["rect"], yS)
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
for d in A["dims"]:
    if d["label"].endswith("table to coffee table"):
        continue                                  # redrawn below as a diagonal
    old = abs(d["b"] - d["a"])
    if d["o"] == "v":
        if d["at"] == tcx and d["a"] == 157.5:    # table to the MB-S / B2-S line: the table end moves
            d["b"] = yS(d["b"])
        elif -100 < d["at"] < 0:                  # inside the stair block
            d["a"], d["b"] = yS(d["a"]), yS(d["b"])
        elif d["at"] < -150:                      # west chains: house rows, and the stair's ends
            m = lambda y: yS(y) if y in (STAIR_N, 357.0) else yH(y)
            d["a"], d["b"] = m(d["a"]), m(d["b"])
        else:
            d["a"], d["b"] = yH(d["a"]), yH(d["b"])
    else:
        if "to KT-E" in d["label"]:               # table to KT-E: follows the table
            d["at"] = yS(d["at"])
        else:
            d["at"] = yH(d["at"])
        if "ext" in d:
            d["ext"] = yH(d["ext"])
    new = abs(d["b"] - d["a"])
    if abs(new - old) > 0.01 and d["label"].startswith(fi(old)):
        d["label"] = fi(new) + d["label"][len(fi(old)):]
    dims.append(d)
A["dims"] = dims
for t in A["texts"]:
    t["at"][1] = (yS if t["at"][0] < 0 else yH)(t["at"][1])
for ln in A["lines"]:
    f = yS if max(x for x, _ in ln["pts"]) <= 0 else yH
    ln["pts"] = [[x, f(y)] for x, y in ln["pts"]]
for p in A["paths"]:
    p["d"] = path(p["d"], yS)                     # the stair's way-up arrow
for c in A["circles"]:
    c["c"][1] = yS(c["c"][1])                     # the chair zone, with the table
A["compass"]["at"][1] = yH(A["compass"]["at"][1])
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
sub("Dining", "11'-0\" × 12'-0\"", "11'-0\" × 14'-0\"")
sub("Dining", "4'-6\" to the MB-S / B2-S line", "6'-6\" to the MB-S / B2-S line")
sub("Kitchen", "L, 100 sq ft", f"L, {kit:.0f} sq ft")
sub("Kitchen", "P6 6'-3\" screens the hob", "P6 8'-3\" screens the hob")
sub("Stair block", "starts 10'-4½\" from the NW corner", "starts 12'-4½\" from the NW corner")
summ["1st floor"] = "not drawn for this option yet (the main layout has layout_floor1.json)"
L["legend"]["summary"] = [[k, v] for k, v in summ.items()]
L["legend"]["assumptions"].insert(0, f"Extended option: the house is 2'-0\" deeper ({fi(depth)}). The kitchen and the dining + "
                                     "living room take it; bedrooms, baths and lobby are unchanged. Wall A with all on it, the "
                                     "dining table and the stair block sit 2'-0\" further south.")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(json.dumps(L, ensure_ascii=False, indent=1))
print("wrote", OUT, f"· house {fi(depth)} deep, {house:.0f} sq ft · kitchen {kit:.0f} sq ft")
