"""Derive the "extended" option: the house 2'-0" deeper (25'-10½" -> 27'-10½" N-S), the extra depth going to
the kitchen and the dining + living room. Every other room keeps its size. Both floors are derived:
  regular/layout.json        -> extended/layout_extended.json         (ground floor)
  regular/layout_floor1.json -> extended/layout_extended_floor1.json  (1st floor, stacked on it)
Build them (the 1st floor comes along through meta.upper_floors) with
  python scripts/build_all.py --layout extended/layout_extended.json --name 2bhk_extended
These files are derived: change the regular/ layouts or this script, then re-run both commands.

Stretch rules (plan y grows south, inches):
- stays: everything north of y = 245 (bedrooms, baths, lobby, P4/P7/P8, sofa, coffee table, fridge, the
  open end of P6, so O2 stays 5'-9" and the fridge stays 3'-3" from KT-E);
- moves 2'-0" south: everything south of y = 245 (Wall A and what stands on it: hob counter, pooja, TV unit,
  main door, windows), the dining table and the whole stair block, with the 1st floor's stair tower and mumty
  (flight A runs along Wall A, so the stair moves as one piece and keeps its risers);
- stretches: walls B, D and P6, the K1 counter, the kitchen and the dining + living room (they cross y = 245),
  and the SW shed / back terrace, which run from the house corner to the stair block.
Changes made only in this option, on both floors unless noted:
- dining table round ø5'-0", 6 seats (table only in 3D), 5'-0" to the MB-S / B2-S line, 3'-6" to KT-E, 4'-0" to DL-S;
  TV unit 1'-0" toward Wall D, clear of the main door; coffee table 2'-0" from both sofa arms;
- attached bath: WC and basin swap places (WC on P4, basin on P8);
- common bath 7'-9" long (was 7'-6"): P3 moves 3" into the lobby, the bedroom doors stay 3'-6" wide where they are;
  its WC moves 8" toward Wall C, clear of the basin;
- ground floor only: exhaust E1 10" × 10" as high as it goes (marked in 3D); store door D6 2'-0" toward NW.
"""
import copy, json, math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layoutlib import ROOT, load, fi

DY, YS = 24.0, 245.0
STAIR_N = 124.5                                   # stair block's north end; it moves to 148.5
OUT_DIR = os.path.join(ROOT, "extended")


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
def move_part(p, f):
    if "rect" in p:
        p["rect"] = rect(p["rect"], f)
    if "c" in p:
        p["c"][1] = f(p["c"][1])
    if "pts" in p:
        p["pts"] = [[x, f(y)] for x, y in p["pts"]]
    if "d" in p:
        p["d"] = path(p["d"], f)


# ------------------------------------------------------------------ the 2'-0" stretch, for either floor
STAIR_ROOMS = {"ext_wc", "store", "stair_column", "flight_a", "landing", "entry_landing", "stair_b2", "stair_well"}
TO_STAIR = ("BW-SW",)                             # walls running from the house corner to the stair block

def stretch(L):
    stair_walls = {w["id"] for w in L["walls"] if w["kind"] == "stair"}
    for w in L["walls"]:
        f = yS if w["id"] in stair_walls else yH
        w["rect"] = rect(w["rect"], f)
        if w["id"] in TO_STAIR:
            w["rect"][3] = yS(STAIR_N)
        if w["axis"] == "y" and "heights" in w:   # height changes along a N-S wall
            w["heights"] = [[f(a), f(b), h] for a, b, h in w["heights"]]
    for rm in L["rooms"]:
        f = yS if rm["id"] in STAIR_ROOMS else yH
        rm["rects"] = [rect(r, f) for r in rm["rects"]]
        if rm["id"] == "back_terrace":
            for r in rm["rects"]:
                if r[3] == STAIR_N:
                    r[3] = yS(STAIR_N)
        for t in rm.get("labels", []):
            t["at"][1] = f(t["at"][1])
    WB = {w["id"]: w for w in L["walls"]}
    for rw in L["room_walls"]:
        f = yS if rw["wall"] in stair_walls else yH
        x1, y1, x2, y2 = rw["face"]
        rw["face"] = [x1, f(y1), x2, f(y2)]
        if rw["wall"] in TO_STAIR:
            rw["face"][3] = yS(STAIR_N)
        if WB[rw["wall"]]["axis"] == "y":
            rw["label"]["at"] = f(rw["label"]["at"])
        for pc in rw["label"].get("pieces", {}).values():
            pc["at"][1] = f(pc["at"][1])
    for j in L["junctions"]:
        f = yS if set(j["walls"]) & stair_walls else yH
        j["rect"] = rect(j["rect"], f)

    for op in L["openings"]:
        on_mumty = op.get("walls", "").startswith("MT-")
        f = yS if op.get("wall") in stair_walls or on_mumty else yH
        if (op.get("wall") and WB[op["wall"]]["axis"] == "y") or on_mumty:
            op["span"] = [f(v) for v in op["span"]]
        if op.get("swing"):
            for k in ("hinge", "leaf", "closed"):
                op["swing"][k][1] = f(op["swing"][k][1])
    OP = {o["id"]: o for o in L["openings"]}
    a, b = 157.5, yH(301.5)                       # living window W3 stays centred on the longer DL-E
    OP["W3"]["span"] = [(a + b) / 2 - 30, (a + b) / 2 + 30]
    OP["W3"]["position"] = f"centred, {fi((b - a - 60) / 2)} each side"

    for fu in L["furniture"]:
        if fu["id"] == "k1_sink_counter":         # the counter runs on to Wall A; the sink stays by P8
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

    for k in ("flights", "landings", "slabs"):
        for it in L["stair"][k]:
            it["rect"] = rect(it["rect"], yS)
    L["stair"]["region"] = [rect(r, yS) for r in L["stair"].get("region", [])]
    for r in L["railings"]:
        r["from"][1] = yS(r["from"][1]); r["to"][1] = yS(r["to"][1])
    for c in L["columns"]:
        c["rect"] = rect(c["rect"], yS)

    T = L["terrace"]                              # roof: slab and NE/SE sheds follow the house; SW shed runs to the stair
    T["slab"]["rect"] = rect(T["slab"]["rect"], yH)
    for sh in T["sheds"]:
        sh["rect"] = rect(sh["rect"], yH)
        if sh["wall"] == "Wall D":
            sh["rect"][3] = yS(STAIR_N)
        if "label_at" in sh:
            sh["label_at"][1] = yH(sh["label_at"][1])
    for p in T["parapets"]:
        if p["id"] in ("PT-SW", "PT1-SW"):
            p["rect"][3] = yS(STAIR_N)
        elif p["id"] == "PT-ST1":
            p["rect"] = rect(p["rect"], yS)
        elif p["id"] == "PT-ST2":
            p["rect"] = [p["rect"][0], yS(p["rect"][1]), p["rect"][2], yH(p["rect"][3])]
        else:
            p["rect"] = rect(p["rect"], yH)
    if T.get("mumty"):                            # the mumty sits on the stair tower: it moves with it
        for w in T["mumty"]["walls"]:
            w["rect"] = rect(w["rect"], yS)
        T["mumty"]["roof"]["rect"] = rect(T["mumty"]["roof"]["rect"], yS)

    A = L["annotations"]
    dims = []
    for d in A["dims"]:
        old = abs(d["b"] - d["a"])
        if d["o"] == "v":
            if -100 < d["at"] < 0:                # inside the stair block
                d["a"], d["b"] = yS(d["a"]), yS(d["b"])
            elif d["at"] < -150:                  # west chains: house rows, and the stair's ends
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
    A["dims"] = dims
    for t in A["texts"]:
        t["at"][1] = (yS if t["at"][0] < 0 else yH)(t["at"][1])
    for ln in A["lines"]:
        f = yS if max(x for x, _ in ln["pts"]) <= 0 else yH
        ln["pts"] = [[x, f(y)] for x, y in ln["pts"]]
    for p in A["paths"]:
        p["d"] = path(p["d"], yS)                 # the stair's way-up arrows (and the 1F entry route)
    A["compass"]["at"][1] = yH(A["compass"]["at"][1])
    L["meta"]["svg"]["viewBox"][3] += DY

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
    return kit


def room_area(x1, y1, x2, y2):
    return (x2 - x1) * (y2 - y1) / 144


# ------------------------------------------------------------------ coffee table 2'-0" from the sofa (both arms)
def coffee_gap(L):
    """Coffee table moved 6" away from each sofa arm, so it is 2'-0" from both (was 1'-6"); the dims round it follow."""
    F = {f["id"]: f for f in L["furniture"]}
    ct = F["coffee_table"]["parts"][0]["rect"]
    sofa = F["l_sofa"]["parts"][0]["pts"]          # seat front of the P7 arm (y), of the Wall B arm (x)
    front_y = max(y for x, y in sofa if x < 372); front_x = 372.0
    dy = front_y + 24 - ct[1]; dx = (front_x - 24) - ct[2]
    F["coffee_table"]["parts"][0]["rect"] = [ct[0] + dx, ct[1] + dy, ct[2] + dx, ct[3] + dy]
    for t in F["coffee_table"]["labels"]:
        t["at"] = [t["at"][0] + dx, t["at"][1] + dy]
    c = F["coffee_table"]["parts"][0]["rect"]
    tv_top = F["tv_living"]["parts"][0]["rect"][1]
    for d in L["annotations"]["dims"]:
        if d["o"] == "v" and d["a"] == front_y and abs(d["b"] - ct[1]) < 0.01:          # sofa to coffee table
            d["b"] = c[1]; d["label"] = fi(d["b"] - d["a"])
        elif d["o"] == "h" and abs(d["a"] - ct[2]) < 0.01 and d["b"] == front_x:       # coffee table to the Wall B arm
            d["a"] = c[2]; d["label"] = fi(d["b"] - d["a"])
        elif d["label"].endswith("table to TV"):                                      # coffee table to TV
            d["a"] = c[3]; d["b"] = tv_top; d["label"] = f"{fi(d['b'] - d['a'])} table to TV"
    return c


# ------------------------------------------------------------------ dining table: a 6-seater, round ø5'-0"
WALL_A_IN = yH(301.5)                              # inner face of Wall A
KTE_X = 156.0                                      # dining face of P6 (KT-E)

def six_seater(L):
    """Round ø5'-0" for 6, 3'-6" from KT-E (P6) and 5'-0" from the MB-S / B2-S line (so 4'-0" from DL-S)."""
    A = L["annotations"]
    TBL = [f for f in L["furniture"] if f["id"] == "dining_table"][0]
    tr = 30.0
    tcx, tcy = KTE_X + 42 + tr, 157.5 + 60 + tr
    TBL["parts"] = [dict(TBL["parts"][0], c=[tcx, tcy], r=tr)]      # the table only: no chairs in 3D
    TBL["labels"] = [{"t": "TABLE ø5'-0\"", "at": [tcx, tcy - 2], "size": 3, "weight": "bold"},
                     {"t": "round, 6 seats", "at": [tcx, tcy + 2.5], "size": 2.7}]
    dims = []
    for d in A["dims"]:                            # the table's distances to the walls round it
        if d["label"].endswith("table to coffee table"):
            continue                               # redrawn below as a diagonal
        if d["label"].endswith("to MB-S / B2-S line"):
            d.update(at=tcx, a=157.5, b=tcy - tr)
        elif d["label"].endswith("to DL-S"):
            d.update(at=tcx, a=tcy + tr, b=WALL_A_IN)
        elif d["label"].endswith("to KT-E"):
            d.update(at=tcy, a=KTE_X, b=tcx - tr)
        else:
            dims.append(d); continue
        d["label"] = f"{fi(abs(d['b'] - d['a']))} {d['label'].split(' ', 1)[1]}"
        dims.append(d)
    A["dims"] = dims
    for c in A["circles"]:                         # the chair zone: chairs pulled out 2'-0"
        c["c"] = [tcx, tcy]; c["r"] = tr + 24
    for t in A["texts"]:
        if t["t"].startswith("chairs ø"):
            t["t"] = f"chairs ø{fi(2 * (tr + 24))}"; t["at"] = [tcx + 18, tcy + tr + 21]
    px_, py_ = 192, WALL_A_IN - 12                 # pooja (its NE corner) to the table edge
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
    ct = [f for f in L["furniture"] if f["id"] == "coffee_table"][0]["parts"][0]["rect"]
    cx_, cy_ = ct[0], ct[3]                        # table to coffee table: to its nearest corner, as a diagonal
    vx, vy = cx_ - tcx, cy_ - tcy; dist = math.hypot(vx, vy)
    qx, qy = tcx + tr * vx / dist, tcy + tr * vy / dist
    A["lines"].append({"pts": [[round(qx, 3), round(qy, 3)], [cx_, cy_]], "style": "clear"})
    A["texts"].append({"t": f"{fi(dist - tr)} table to coffee table",
                       "at": [round((qx + cx_) / 2, 3), round((qy + cy_) / 2 - 2.5, 3)],
                       "size": 2.7, "weight": "bold", "color": "#3c7d77",
                       "rot": round(math.degrees(math.atan2(cy_ - qy, cx_ - qx)), 3)})
    return tcy - tr - 157.5                        # gap to the MB-S / B2-S line


def tv_shift(L):
    """TV unit 1'-0" toward Wall D (SW), so its side is not right at the main door."""
    TV = [f for f in L["furniture"] if f["id"] == "tv_living"][0]
    for p_ in TV["parts"]:
        p_["rect"][0] -= 12; p_["rect"][2] -= 12
    for t in TV["labels"]:
        t["at"][0] -= 12
    tv_e = TV["parts"][0]["rect"][2]
    md_w = [o for o in L["openings"] if o["id"] == "MD"][0]["span"][0]
    L["annotations"]["dims"].append({"o": "h", "a": tv_e, "b": md_w, "at": WALL_A_IN - 9, "label": fi(md_w - tv_e),
                                     "style": "clear", "size": 2.4})
    return md_w - tv_e


def bath_changes(L, pre):
    """Attached bath: WC and basin swap (WC on P4 by the shower, basin on P8). Common bath 7'-9" long:
    P3 moves 3" into the lobby; bedroom doors D1, D2 stay 3'-6" wide where they are (1½" of wall beside them)."""
    F = {f["id"]: f for f in L["furniture"]}
    wc, bs = F["ab_wc"], F["ab_basin"]
    wc["parts"][0]["rect"] = [44, 157.5, 62, 184.5]; wc["labels"][0]["at"] = [53, 171]
    bs["parts"][0]["rect"] = [26, 200, 44, 217.5]; bs["labels"][0]["at"] = [35, 209]
    # common bath: the WC moves 8" toward Wall C, leaving 8" between it and the basin (WC centre 1'-3" from the basin)
    cwc, cbs = F["cb_wc"], F["cb_basin"]
    GAP = 8.0
    r = cwc["parts"][0]["rect"]; shift = r[3] + GAP - cbs["parts"][0]["rect"][1]
    cwc["parts"][0]["rect"] = [r[0], r[1] - shift, r[2], r[3] - shift]
    cwc["labels"][0]["at"][1] -= shift
    L["annotations"]["dims"].append({"o": "v", "a": cwc["parts"][0]["rect"][3], "b": cbs["parts"][0]["rect"][1], "at": 195,
                                     "label": fi(GAP), "style": "clear", "size": 2.2})
    D = 3.0
    W = {w["id"]: w for w in L["walls"]}
    r = W["P3"]["rect"]; W["P3"]["rect"] = [r[0], r[1] + D, r[2], r[3] + D]
    for rm in L["rooms"]:
        if rm["id"] == "common_bath":
            rm["rects"][0][3] += D
            for t in rm["labels"]:
                t["t"] = t["t"].replace("4'-6\" × 7'-6\"", "4'-6\" × 7'-9\"").replace("34 sq ft", "35 sq ft")
        if rm["id"] == "lobby":
            rm["rects"][0][1] += D
            for t in rm["labels"]:
                t["t"] = t["t"].replace("4'-6\" × 4'-1½\"", "4'-6\" × 3'-10½\"")
    for j in L["junctions"]:
        if j["id"] in (pre + "J5", pre + "J6"):
            j["rect"][1] += D; j["rect"][3] += D
    for rw in L["room_walls"]:
        if rw["id"] == pre + "CB-S":
            rw["face"][1] += D; rw["face"][3] += D
            for pc in rw["label"].get("pieces", {}).values():
                pc["at"][1] += D
    d4 = [o for o in L["openings"] if o["id"] == "D4"][0]
    for k in ("hinge", "leaf", "closed"):
        d4["swing"][k][1] += D
    for d in L["annotations"]["dims"]:
        if d["o"] == "v" and d["at"] == 230 and d["a"] == 9 and d["b"] == 99:
            d["b"] += D; d["label"] = fi(d["b"] - d["a"])
        if d["o"] == "v" and d["at"] == 228 and d["a"] == 103.5 and d["b"] == 153:
            d["a"] += D; d["label"] = fi(d["b"] - d["a"])


DW_RECESS = 1.5                                    # dishwasher floor recess: 85 cm unit under the 82.6 cm clear of the counter


def kitchen_fixtures(L):
    """Hob (4-burner) on the Wall A counter K2 and the 90 cm chimney over it, both centred on window W1, so the chimney's
    duct goes straight out through a board in the window's upper part. On the Wall D counter K1: the sink (24 x 18 in)
    pushed into the corner by P8 (the attached bath's wall), and the dishwasher (free-standing, 85 cm) in a gap right
    where the sink's base unit ends, under the counter top: it stands in a 1½" recess in the floor (85 cm tall, 82.6 cm
    clear under the stone).
    Wall cabinets assumed over K1 and over K2 up to W1.
    The plan's hob and sink symbols move to match; the products themselves are placed in 3D by furnish3d.py."""
    import json as _json
    cat = _json.load(open(os.path.join(ROOT, "scripts", "amazon_catalog.json"), encoding="utf-8"))["products"]
    inch = lambda pid, k: cat[pid]["cm"][k] / 2.54
    F = {f["id"]: f for f in L["furniture"]}
    k2, k1 = F["k2_hob_counter"], F["k1_sink_counter"]
    c2 = k2["parts"][0]["rect"]; c1 = k1["parts"][0]["rect"]
    top = k2["parts"][0]["z"][1]                                   # counter top, 34"
    wall_a = c2[3]                                                 # inner face of Wall A
    w1o = [o for o in L["openings"] if o["id"] == "W1"][0]; w1 = w1o["span"]
    wall_t = [w for w in L["walls"] if w["id"] == "Wall A"][0]["rect"]; wall_t = wall_t[3] - wall_t[1]   # Wall A thickness
    mid = (w1[0] + w1[1]) / 2                                      # centred on the window
    cy = (c2[1] + c2[3]) / 2
    sw, sd = inch("stove_4", "W"), inch("stove_4", "D")
    stove = [mid - sw / 2, cy - sd / 2, mid + sw / 2, cy + sd / 2]
    chw, chd = inch("chimney_90", "W"), inch("chimney_90", "D")
    chim = [mid - chw / 2, wall_a - chd, mid + chw / 2, wall_a]
    chim_z = round(top + inch("stove_4", "H") + 26)                # 2'-2" above the hob
    kw, kd = inch("sink_24", "W"), inch("sink_24", "D")            # 24" along the counter, 18" across it
    corner = c2[1]                                                 # where K2's run starts: the corner square
    dww, dwd = inch("dw_fx14", "W"), inch("dw_fx14", "D")
    x_mid = (c1[0] + c1[2]) / 2                                    # sink pushed into K1's corner by P8 (the attached bath's wall),
    sink = [x_mid - kd / 2, c1[1] + 2, x_mid + kd / 2, c1[1] + 2 + kw]   # its bowl 2" off P8
    sc = (x_mid, (sink[1] + sink[3]) / 2)
    dw = [c1[0], sink[3] + 1.5, c1[0] + dwd, sink[3] + 1.5 + dww] # the dishwasher right where the sink's base unit ends
    dw = [round(v, 2) for v in dw]
    L["furniture"].append({"id": "dishwasher", "parts": [{"shape": "rect", "fill": "#f6f6f4", "stroke": "#555", "sw": 0.35, "rect": dw}],
                           "labels": [{"t": "DW", "at": [(dw[0] + dw[2]) / 2, (dw[1] + dw[3]) / 2 - 1], "size": 2.6, "weight": "bold"},
                                      {"t": f"{fi(dww)} × {fi(dwd)}", "at": [(dw[0] + dw[2]) / 2, (dw[1] + dw[3]) / 2 + 2.6], "size": 1.9},
                                      {"t": "under the counter,", "at": [(dw[0] + dw[2]) / 2, (dw[1] + dw[3]) / 2 + 5.4], "size": 1.6, "color": "#777"},
                                      {"t": "floor recessed 1½\"", "at": [(dw[0] + dw[2]) / 2, (dw[1] + dw[3]) / 2 + 7.8], "size": 1.6, "color": "#777"}]})
    L["counter_gaps"] = {"k1_sink_counter": [[dw[1], dw[3]]]}
    kh = cat["sink_24"]["cm"]["H"] / 2.54                         # the sink labelled with its size and bowl depth
    k1["labels"] = [t for t in k1["labels"] if t["t"] != "sink"] + [
        {"t": "SINK", "at": [round(sc[0], 2), round(sink[1] + 4.2, 2)], "size": 2.4, "weight": "bold"},
        {"t": f"{fi(kw)} × {fi(kd)}", "at": [round(sc[0], 2), round(sink[1] + 7.6, 2)], "size": 1.9},
        {"t": f"{round(kh)}\" deep", "at": [round(sc[0], 2), round(sink[1] + 10.6, 2)], "size": 1.7, "color": "#555"}]
    k1["parts"][2]["c"] = [round(sc[0], 2), round(sink[3] - 5, 2)]
    # plan: 4 burners on the new hob, the sink at its product size; both 2D only (the products are drawn in 3D)
    k2["parts"] = [k2["parts"][0]] + [{"shape": "circle", "stroke": "#555", "sw": 0.35, "c": [round(mid + dx, 2), round(cy + dy, 2)], "r": 3.6}
                                      for dx in (-5.6, 5.6) for dy in (-4.6, 4.6)] + \
                  [{"shape": "rect", "fill": "none", "stroke": "#555", "sw": 0.3, "rect": [round(v, 2) for v in stove]}]
    for t in k2["labels"]:
        if t["t"] == "hob":
            t["t"] = "4-burner hob"; t["at"] = [round(mid, 2), round(c2[1] + 2.6, 2)]; t["size"] = 2.3
        else:
            t["at"][0] = (c2[0] + w1[0]) / 2                       # the K2 name moves to the counter beside the window
    k1["parts"][1]["rect"] = [round(v, 2) for v in sink]; k1["parts"][1].pop("z", None)
    k1["parts"][2]["c"] = [round(sc[0], 2), round(sc[1] + 5, 2)]; k1["parts"][2].pop("z", None)
    L["fixtures3d"] = [
        {"product": "stove_4", "piece": "hob", "rect": [round(v, 2) for v in stove], "back": "S", "z0": top},
        {"product": "chimney_90", "piece": "chimney", "rect": [round(v, 2) for v in chim], "back": "S", "z0": chim_z,
         "duct": {"wall": wall_t, "win": [w1[0], w1[1], w1o["sill"], w1o["sill"] + w1o["height"]]}},
        {"product": "sink_24", "piece": "sink", "rect": [round(v, 2) for v in sink], "back": "W", "z0": top},
        {"product": "dw_fx14", "piece": "dishwasher", "rect": dw, "back": "W", "z0": -DW_RECESS},
    ]
    cab_d, cab_z = 13, [54, 84]                                    # 1'-1" deep, 4'-6" to 7'-0"
    cabs = [{"rect": [c1[0], c1[1], c1[0] + cab_d, wall_a], "back": "W", "z": cab_z},
            {"rect": [c1[0] + cab_d, wall_a - cab_d, w1[0], wall_a], "back": "S", "z": cab_z}]
    L["cabinets3d"] = [dict(c, rect=[round(v, 2) for v in c["rect"]]) for c in cabs]
    A = L["annotations"]                                           # overhead items on the plan: dashed outlines
    for r in [c["rect"] for c in cabs] + [chim]:
        x1, y1, x2, y2 = r
        A["lines"] += [{"pts": [[x1, y1], [x2, y1]], "style": "upper"}, {"pts": [[x2, y1], [x2, y2]], "style": "upper"},
                       {"pts": [[x2, y2], [x1, y2]], "style": "upper"}, {"pts": [[x1, y2], [x1, y1]], "style": "upper"}]
    A["texts"] += [{"t": "wall cabinets above", "at": [c1[0] + cab_d / 2, (dw[3] + corner) / 2], "size": 2.0, "color": "#777", "rot": -90},
                   {"t": "90 cm chimney above, duct out through W1", "at": [round(mid, 2), round(wall_a - 3, 2)], "size": 1.7, "color": "#777"}]
    return mid, chim_z


# ------------------------------------------------------------------ plan furniture at the real products' sizes
def legend_products(L, pp):
    """legend lines that quote furniture sizes, at the products' sizes"""
    w, d = pp["sofa"]; b = pp["beds"]; fr = pp["fridge"]
    S = dict(L["legend"]["summary"])
    if "Living" in S:
        set_summary(L, "Living", f"10'-0\" × 14'-0\" (SE) · L sofa cum bed {fi(w)} × {fi(d)}, 4 + 2 seats, pull-out bed in the "
                                 f"long side · coffee table 2'-0\" from both sofa fronts · TV unit 4'-11\" with a 65\" TV on the wall, "
                                 f"{fi(pp['md'] - pp['tv'])} clear of the main door")
    if "Dining" in S:
        set_summary(L, "Dining", f"11'-0\" × 14'-0\" (SW) · round sheesham table ø{fi(pp['table'])}, 6 chairs nest under it · "
                                 f"{fi(pp['dl'])} to DL-S (Wall A), 3'-6\" to KT-E (P6) · 5'-0\" to the MB-S / B2-S line at O1 · "
                                 f"bar unit {fi(pp['bar'])} on P4 beside the fridge")
    if "Kitchen" in S:
        set_summary(L, "Kitchen", re.sub(r"fridge [^ ]+ wide", f"fridge {fi(fr[2] - fr[0])} wide", S["Kitchen"]))
    if "Bedroom 2" in S:
        set_summary(L, "Bedroom 2", S["Bedroom 2"] + " · study desk in the SE corner")
    if "Pooja" in S:
        set_summary(L, "Pooja", S["Pooja"].replace("facing north", "facing north, 6\" off P6", 1))
    out = []
    for a in L["legend"]["assumptions"]:
        if a.startswith("King beds"):
            a = f"King beds {fi(b[2] - b[0])} × {fi(b[3] - b[1])}, headboard included (the Solimo bed used in 3D)."
        elif a.startswith("Fridge"):
            a = (f"Fridge {fi(fr[2] - fr[0])} × {fi(fr[3] - fr[1])} (the Samsung side-by-side used in 3D), back against P4 "
                 "(wall MB-S), side against P5.")
        elif a.startswith("Table ø"):
            a = f"Table ø{fi(pp['table'])} (6 chairs nest under it); chair zone ø{fi(pp['table'] + 48)} with chairs pulled out 2'-0\"."
        out.append(a)
    out.append("Furniture is drawn at the sizes of the products used in 3D (scripts/amazon_catalog.json); wardrobes, kitchen "
               "units, wall cabinets and the bar unit are made to measure.")
    L["legend"]["assumptions"] = out


def set_summary(L, key, value):
    L["legend"]["summary"] = [[k, value if k == key else v] for k, v in L["legend"]["summary"]]


def products_on_plan(L):
    """The plan's furniture redrawn at the sizes of the products used in 3D (scripts/amazon_catalog.json), with the
    distances that depend on them. Also: the mandir 6" off P6, a bar unit beside the fridge, and a study desk and chair
    in the south-east corner of bedroom 2."""
    from furnish3d import furnish, size, wall_face
    A = L["annotations"]; F = {f["id"]: f for f in L["furniture"]}
    dims = A["dims"]
    style = lambda f, **kw: {k: v for k, v in f["parts"][0].items() if k in ("fill", "stroke", "sw")} | kw
    # mandir: its own size, 6" off P6 (KT-E), back on Wall A
    mw, md, mh = size("mandir")
    pj = F["pooja"]
    pj["parts"] = [style(pj, shape="rect", z=[0, round(mh, 2)], rect=[KTE_X + 6, WALL_A_IN - md, KTE_X + 6 + mw, WALL_A_IN])]
    mr = [round(v, 2) for v in pj["parts"][0]["rect"]]; pj["parts"][0]["rect"] = mr
    pj["labels"] = [{"t": "MANDIR", "at": [(mr[0] + mr[2]) / 2, mr[1] + 6], "size": 2.6, "weight": "bold"},
                    {"t": f"{fi(mw)} × {fi(md)}", "at": [(mr[0] + mr[2]) / 2, mr[1] + 10], "size": 2.3}]
    dims.append({"o": "h", "a": KTE_X, "b": mr[0], "at": mr[1] + 3, "label": fi(mr[0] - KTE_X), "style": "clear", "size": 2.2})
    M = {}
    for m in furnish(L)["models"]:
        M.setdefault(m["piece"], []).append(m)
    # beds
    for bid in ("bed_master", "bed_2"):
        if bid not in M:
            continue
        x1, y1, x2, y2 = M[bid][0]["rect"]; cx = (x1 + x2) / 2; old = F[bid]["parts"][0]["rect"]; P_ = F[bid]["parts"]
        P_[0]["rect"] = [x1, y1, x2, y2]; P_[1]["rect"] = [x1, y1, x2, y1 + 7]
        P_[2]["rect"] = [x1 + 5, y1 + 10, cx - 2, y1 + 24]; P_[3]["rect"] = [cx + 2, y1 + 10, x2 - 5, y1 + 24]
        F[bid]["labels"] = [{"t": "KING BED", "at": [cx, (y1 + y2) / 2 + 4], "size": 3.3, "weight": "bold"},
                            {"t": f"{fi(x2 - x1)} × {fi(y2 - y1)}", "at": [cx, (y1 + y2) / 2 + 8.5], "size": 3}]
        for d in dims:
            if d["o"] == "h" and d["at"] == 45 and d["b"] == old[0]:
                d["b"] = x1; d["label"] = fi(d["b"] - d["a"])
            elif d["o"] == "h" and d["at"] == 45 and d["a"] == old[2]:
                d["a"] = x2; d["label"] = fi(d["b"] - d["a"])
            elif d["label"].endswith("bed to TV") and old[0] <= d["at"] <= old[2] + 1:
                d["a"] = y2; d["label"] = f"{fi(d['b'] - d['a'])} bed to TV"
    # fridge, washing machine, WCs, basins (the common bath keeps 8" between WC and basin)
    for pid, name in (("fridge", "FRIDGE"), ("wm", "WM")):
        if pid not in M:
            continue
        x1, y1, x2, y2 = M[pid][0]["rect"]; old = F[pid]["parts"][0]["rect"]
        F[pid]["parts"][0]["rect"] = [x1, y1, x2, y2]
        F[pid]["labels"] = [{"t": name, "at": [(x1 + x2) / 2, (y1 + y2) / 2 - 1], "size": 3 if pid == "fridge" else 2.6, "weight": "bold"},
                            {"t": f"{fi(x2 - x1)} × {fi(y2 - y1)}", "at": [(x1 + x2) / 2, (y1 + y2) / 2 + 3.5], "size": 2.4 if pid == "fridge" else 2}]
        if pid == "fridge":
            for d in dims:
                if d.get("ext") == old[2] and d["a"] == old[3]:
                    d["a"] = y2; d["ext"] = x2; d["label"] = fi(d["b"] - d["a"])
    for pid in ("ab_wc", "ab_basin", "cb_wc", "cb_basin"):
        if pid in M:
            r = list(M[pid][0]["rect"])
            if pid == "cb_basin":
                wc = F["cb_wc"]["parts"][0]["rect"]; ln_ = r[3] - r[1]; r = [r[0], wc[3] + 8, r[2], wc[3] + 8 + ln_]
            F[pid]["parts"][0]["rect"] = [round(v, 2) for v in r]
            F[pid]["labels"][0]["at"] = [round((r[0] + r[2]) / 2, 2), round((r[1] + r[3]) / 2 + 1, 2)]
    for d in dims:
        if d["label"] == "0'-8\"" and d["at"] == 195:
            d["a"] = F["cb_wc"]["parts"][0]["rect"][3]; d["b"] = F["cb_basin"]["parts"][0]["rect"][1]
    # TV unit, with the 65" TV on the wall over it
    unit = next(m for m in M["tv_living"] if m["type"] == "tv_unit"); tv = next(m for m in M["tv_living"] if m["type"] == "tv")
    TV = F["tv_living"]; old = TV["parts"][0]["rect"]; ur = unit["rect"]
    TV["parts"][0]["rect"] = ur; TV["parts"][1]["rect"] = tv["rect"]; TV["parts"][1]["z"] = [tv["z0"], round(tv["z0"] + tv["h"], 2)]
    TV["labels"] = [{"t": f"TV UNIT {fi(ur[2] - ur[0])} × {fi(ur[3] - ur[1])}", "at": [(ur[0] + ur[2]) / 2, (ur[1] + ur[3]) / 2 - 0.5], "size": 2.5},
                    {"t": "65\" TV on the wall above", "at": [(ur[0] + ur[2]) / 2, (ur[1] + ur[3]) / 2 + 3], "size": 2.1}]
    md_w = [o for o in L["openings"] if o["id"] == "MD"][0]["span"][0]
    for d in dims:
        if d["o"] == "h" and d["a"] == old[2] and d["b"] == md_w:
            d["a"] = ur[2]; d["label"] = fi(d["b"] - d["a"])
    # the sofa: a U, or an L with seats on both sides (here an L sofa cum bed, 4 + 2)
    s = M["l_sofa"][0]; x1, y1, x2, y2 = s["rect"]; D = s["depth"]; cx = (x1 + x2) / 2; SF = F["l_sofa"]
    base = SF["parts"][0]; back_style = {"fill": "#cfc4a6"}; seam = {"stroke": "#a39a82", "sw": 0.25}
    U = s["type"] == "sofa_u"
    if U:
        al = (y2 - 6 - y1 - D) / 2
        SF["parts"] = [dict(base, pts=[[x1, y1], [x2, y1], [x2, y2], [x2 - D, y2], [x2 - D, y1 + D], [x1 + D, y1 + D], [x1 + D, y2], [x1, y2]])]
        SF["parts"] += [dict(back_style, shape="rect", rect=r, z=[17, round(s["h"], 2)], only3d=True)
                        for r in ([x1, y1, x2, y1 + 7], [x1, y1 + 7, x1 + 7, y2 - 6], [x2 - 7, y1 + 7, x2, y2 - 6])]
        SF["parts"] += [dict(seam, shape="path", d=f"M{x1},{y1 + 7} H{x2} M{x1 + 7},{y1 + 7} V{y2 - 6} M{x2 - 7},{y1 + 7} V{y2 - 6} "
                                                 f"M{x1},{y2 - 6} H{x1 + D} M{x2 - D},{y2 - 6} H{x2}")]
        SF["parts"] += [dict(seam, shape="line", pts=p) for p in
                        ([[x1 + D, y1 + 7], [x1 + D, y1 + D]], [[cx, y1 + 7], [cx, y1 + D]], [[x2 - D, y1 + 7], [x2 - D, y1 + D]],
                         [[x1 + 7, y1 + D + al], [x1 + D, y1 + D + al]], [[x2 - D, y1 + D + al], [x2 - 7, y1 + D + al]])]
        SF["labels"] = [{"t": "U SOFA · 8 seats", "at": [cx, y1 + 16], "size": 3, "weight": "bold"},
                        {"t": f"{fi(x2 - x1)} back on P7", "at": [cx, y1 + 4.6], "size": 2.6, "weight": "bold", "color": "#333"},
                        {"t": f"{fi(y2 - y1)}", "at": [x1 + 3.6, (y1 + y2) / 2], "size": 2.5, "weight": "bold", "color": "#333", "rot": -90},
                        {"t": f"{fi(y2 - y1)}", "at": [x2 - 3.4, (y1 + y2) / 2], "size": 2.5, "weight": "bold", "color": "#333", "rot": -90}]
    else:                                          # L: long side on P7 (arm at its west end), short side down Wall B (arm at its end)
        arm, sw_ = s.get("arm", 6), s.get("seat_w", 24)
        SF["parts"] = [dict(base, pts=[[x1, y1], [x2, y1], [x2, y2], [x2 - D, y2], [x2 - D, y1 + D], [x1, y1 + D]])]
        SF["parts"] += [dict(back_style, shape="rect", rect=r, z=[17, round(s["h"], 2)], only3d=True)
                        for r in ([x1, y1, x2, y1 + 7], [x2 - 7, y1 + 7, x2, y2 - arm])]
        SF["parts"] += [dict(seam, shape="path", d=f"M{x1 + arm},{y1 + 7} H{x2 - 7} V{y2 - arm} H{x2 - D} M{x1 + arm},{y1} V{y1 + D}")]
        n_long = round((x2 - D - x1 - arm) / sw_)
        SF["parts"] += [dict(seam, shape="line", pts=[[x1 + arm + k * sw_, y1 + 7], [x1 + arm + k * sw_, y1 + D]]) for k in range(1, n_long + 1)]
        n_short = round((y2 - arm - y1 - D) / sw_)
        SF["parts"] += [dict(seam, shape="line", pts=[[x2 - D, y1 + D + k * sw_], [x2 - 7, y1 + D + k * sw_]]) for k in range(1, n_short)]
        SF["labels"] = [{"t": f"L SOFA CUM BED · {n_long + 1} + {n_short} seats", "at": [(x1 + x2 - D) / 2, y1 + 17], "size": 2.8, "weight": "bold"},
                        {"t": f"{fi(x2 - x1)} back on P7, pull-out bed", "at": [(x1 + x2) / 2, y1 + 4.6], "size": 2.5, "weight": "bold", "color": "#333"},
                        {"t": f"{fi(y2 - y1)} on Wall B", "at": [x2 - 3.4, (y1 + D + y2) / 2], "size": 2.4, "weight": "bold", "color": "#333", "rot": -90}]
    keep = []
    if U:                                          # round nesting centre tables in the U
        tabs = sorted(M["coffee_table"], key=lambda m: -(m["rect"][2] - m["rect"][0]))
        (b1, b2) = [m["rect"] for m in tabs]
        rb, rs = (b1[2] - b1[0]) / 2, (b2[2] - b2[0]) / 2; cb = [(b1[0] + b1[2]) / 2, (b1[1] + b1[3]) / 2]; cs = [(b2[0] + b2[2]) / 2, (b2[1] + b2[3]) / 2]
        CT = F["coffee_table"]; cst = style(CT)
        CT["parts"] = [dict(cst, shape="circle", c=[round(v, 2) for v in cs], r=round(rs, 2), z=[0, round(tabs[1]["h"], 2)]),
                       dict(cst, shape="circle", c=[round(v, 2) for v in cb], r=round(rb, 2), z=[0, round(tabs[0]["h"], 2)])]
        CT["labels"] = [{"t": "CENTRE TABLES", "at": [cb[0], cb[1] - 0.5], "size": 2.1, "weight": "bold"},
                        {"t": f"ø{fi(2 * rb)} + ø{fi(2 * rs)}", "at": [cb[0], cb[1] + 2.8], "size": 2.0}]
        far, near_x = b2[3], b1[2]
    else:                                          # the rectangular coffee table, 2'-0" from both sofa fronts
        c = M["coffee_table"][0]["rect"]; CT = F["coffee_table"]
        CT["parts"] = [style(CT, shape="rect", rect=[round(v, 2) for v in c], z=[0, round(M["coffee_table"][0]["h"], 2)])]
        CT["labels"] = [{"t": "COFFEE TABLE", "at": [(c[0] + c[2]) / 2, (c[1] + c[3]) / 2 - 1], "size": 2.6, "weight": "bold"},
                        {"t": f"{fi(c[2] - c[0])} × {fi(c[3] - c[1])}", "at": [(c[0] + c[2]) / 2, (c[1] + c[3]) / 2 + 3], "size": 2.3}]
        b1 = c; cb = [(c[0] + c[2]) / 2, (c[1] + c[3]) / 2]; far, near_x = c[3], c[2]
    for d in dims:
        if d["o"] == "v" and d["label"] == "2'-0\"" and d["at"] == 316:            # back seats to the table
            d.update(a=y1 + D, b=b1[1], at=cb[0])
        elif d["o"] == "h" and d["label"] == "2'-0\"" and d["at"] == 222:          # the table to the other side's seats
            d.update(a=near_x, b=x2 - D, at=cb[1], label=fi(x2 - D - near_x))
        elif d["label"].endswith("table to TV"):
            d.update(a=far, b=ur[1], at=(cb[0] + 6) if U else (b1[0] + 6), label=f"{fi(ur[1] - far)} table to TV")
        elif d["label"].endswith("sofa to TV"):
            d.update(a=y1 + D, b=ur[1], at=b1[0] - 3, label=f"{fi(ur[1] - y1 - D)} sofa to TV")
        elif d["o"] == "v" and d["a"] == 157.5 and d["b"] == 193.5:                # the sofa's seat depths
            d.update(b=y1 + D, at=(x1 + D + 4) if U else (x1 + arm + 6), label=fi(D))
        elif d["o"] == "h" and d["a"] == 372 and d["b"] == 408:
            d.update(a=x2 - D, b=x2, at=(y2 + 4) if U else (y2 - arm - 6), label=fi(D))
        keep.append(d)
    if U:
        keep.append({"o": "v", "a": y2, "b": ur[1], "at": x1 + D / 2, "label": f"{fi(ur[1] - y2)} sofa to TV unit", "style": "clear", "size": 2.6})
    A["dims"] = dims = keep
    # dining: the SONA table (ø4'-10"), still 3'-6" from KT-E and 5'-0" from the MB-S / B2-S line
    t = M["dining_table"][0]; tr = (t["rect"][2] - t["rect"][0]) / 2
    tcx, tcy = KTE_X + 42 + tr, 157.5 + 60 + tr
    TB = F["dining_table"]; TB["parts"][0].update(c=[tcx, tcy], r=round(tr, 2), z=[0, round(t["h"], 2)])
    TB["labels"] = [{"t": f"TABLE ø{fi(2 * tr)}", "at": [tcx, tcy - 2], "size": 3, "weight": "bold"},
                    {"t": "6 chairs tuck under", "at": [tcx, tcy + 2.5], "size": 2.6}]
    for d in dims:
        if d["label"].endswith("to MB-S / B2-S line"):
            d.update(at=tcx, a=157.5, b=tcy - tr, label=f"{fi(tcy - tr - 157.5)} to MB-S / B2-S line")
        elif d["label"].endswith("to DL-S"):
            d.update(at=tcx, a=tcy + tr, b=WALL_A_IN, label=f"{fi(WALL_A_IN - tcy - tr)} to DL-S")
        elif d["label"].endswith("to KT-E"):
            d.update(at=tcy, a=KTE_X, b=tcx - tr, label=f"{fi(tcx - tr - KTE_X)} to KT-E")
    for c in A["circles"]:
        c["c"] = [tcx, tcy]; c["r"] = tr + 24
    for tx in A["texts"]:
        if tx["t"].startswith("chairs ø"):
            tx["t"] = f"chairs ø{fi(2 * (tr + 24))}"; tx["at"] = [tcx + 18, tcy + tr + 21]
    def diagonal(px_, py_, text):                  # from the table's edge toward a point, labelled along the line
        vx, vy = px_ - tcx, py_ - tcy; dist = math.hypot(vx, vy)
        qx, qy = tcx + tr * vx / dist, tcy + tr * vy / dist
        A["lines"].append({"pts": [[round(qx, 3), round(qy, 3)], [round(px_, 3), round(py_, 3)]], "style": "clear"})
        rot = math.degrees(math.atan2(py_ - qy, px_ - qx))
        rot = rot - 180 if rot > 90 else rot + 180 if rot < -90 else rot      # keep the text the right way up
        A["texts"].append({"t": f"{fi(dist - tr)} {text}", "at": [round((qx + px_) / 2 - 2.5 * math.sin(math.radians(rot)), 3),
                           round((qy + py_) / 2 - 2.5 * math.cos(math.radians(rot)), 3)],
                           "size": 2.7, "weight": "bold", "color": "#3c7d77", "rot": round(rot, 3)})
    A["lines"] = [ln for ln in A["lines"] if not (ln.get("style") == "clear" and len(ln["pts"]) == 2 and
                  (ln["pts"][0] == [192, WALL_A_IN - 12] or ln["pts"][1] == [300.0, 238.5]))]
    A["texts"] = [tx for tx in A["texts"] if not ("pooja to table" in tx["t"] or "table to coffee table" in tx["t"])]
    diagonal(mr[2], mr[1], "mandir to table")
    diagonal(x1, y2 if U else y1 + D, "table to sofa")
    # bar unit beside the fridge, on P4 (MB-S), up to the lobby opening O1: base cabinet + glass shelves over it
    fr = F["fridge"]["parts"][0]["rect"]; o1 = [d for d in dims if d["label"].startswith("O1 ")]
    bx1, bx2 = fr[2] + 1.5, (o1[0]["a"] if o1 else 181.5) - 1.5
    L["furniture"].append({"id": "bar_unit", "parts": [{"shape": "rect", "fill": "#dccbb0", "stroke": "#8a826f", "sw": 0.35,
                           "z": [0, 36], "rect": [bx1, 157.5, bx2, 173.5]}],
                           "labels": [{"t": "BAR", "at": [(bx1 + bx2) / 2, 163.6], "size": 2.8, "weight": "bold"},
                                      {"t": f"{fi(bx2 - bx1)} × 1'-4\"", "at": [(bx1 + bx2) / 2, 167.6], "size": 2.2},
                                      {"t": "glass shelves over", "at": [(bx1 + bx2) / 2, 171.3], "size": 1.8, "color": "#777"}]})
    dims.append({"o": "v", "a": 173.5, "b": 226.5, "at": 160, "label": f"{fi(226.5 - 173.5)} clear", "style": "clear", "size": 2.3})
    for d in dims:                                 # O2's own dimension moves off the bar, into the opening below it
        if d["label"].startswith("O2 "):
            d["at"] = 166
    # study desk and chair in bedroom 2's south-east corner: window light from the left, clear of the curtains
    if "bed_2" in M:
        b = M["bed_2"][0]["rect"]; bx, by = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        east = wall_face(L, bx, by, "E")[0]; south = wall_face(L, bx, by, "S")[0]
        dw, dd, dh = size("desk_neo"); cw, cd_, ch = size("chair_c104")
        dr = [east - dw, south - dd, east, south]; dcx = (dr[0] + dr[2]) / 2
        L["furniture"].append({"id": "study_desk", "parts": [{"shape": "rect", "fill": "#d6d0c4", "stroke": "#8a826f", "sw": 0.35,
                               "z": [0, round(dh, 2)], "rect": [round(v, 2) for v in dr]}],
                               "labels": [{"t": "STUDY DESK", "at": [dcx, dr[1] + 10], "size": 2.4, "weight": "bold"},
                                          {"t": f"{fi(dw)} × {fi(dd)}", "at": [dcx, dr[1] + 14], "size": 2.1}]})
        ccy = dr[1] - 7
        L["furniture"].append({"id": "study_chair", "back3d": "N",
                               "parts": [{"shape": "circle", "fill": "#e4e0d8", "stroke": "#8a826f", "sw": 0.3,
                                          "c": [round(dcx, 2), round(ccy, 2)], "r": round(cw / 2, 2), "z": [0, round(ch, 2)]}],
                               "labels": [{"t": "chair", "at": [dcx, ccy + 1], "size": 2.2}]})
    return {"tv": ur[2], "md": md_w, "sofa": (x2 - x1, y2 - y1), "table": 2 * tr, "dl": WALL_A_IN - tcy - tr,
            "fridge": fr, "bar": bx2 - bx1, "beds": M["bed_master"][0]["rect"]}


def summary_sub(L, subs):
    summ = dict(L["legend"]["summary"])
    for key, a_, b_ in subs:
        assert a_ in summ[key], (key, a_)
        summ[key] = summ[key].replace(a_, b_)
    L["legend"]["summary"] = [[k, v] for k, v in summ.items()]


depth = yH(310.5)
KITCHEN_NOTE = ("Kitchen: hob and 90 cm chimney centred on W1, the chimney 2'-2\" above the hob; its duct goes straight out "
                "through a board fitted in W1's upper part (glass stays below it). Sink in K1's corner by P8; right after it the "
                "dishwasher (free-standing, 85 cm high) under the counter top, standing in a 1½\" (4 cm) recess in the floor, as "
                "the 2'-10\" counter leaves 82.6 cm under its stone. "
                "Wall cabinets assumed, 1'-1\" deep, from 4'-6\" to 7'-0\", over K1 and over K2 up to W1.")
EXT_NOTE = (f"Extended option: the house is 2'-0\" deeper ({fi(depth)}). The kitchen and the dining + living room take it; "
            "bedrooms, baths and lobby are unchanged. Wall A with all on it, the dining table and the stair block sit "
            "2'-0\" further south.")
BATH_NOTE = ("Attached bath: WC on P4 beside the shower, basin on P8. Common bath 7'-9\" (P3 3\" into the lobby, which is "
             "3'-10½\"), WC 8\" clear of the basin; bedroom doors D1, D2 unchanged, 3'-6\" wide.")

# ================================================================== ground floor
G = copy.deepcopy(load(os.path.join(ROOT, "regular", "layout.json")))
kit = stretch(G)
OP = {o["id"]: o for o in G["openings"]}
# attached-bath exhaust E1: it now opens under the mid landing (soffit 8'-6¼"), not under flight B (about 6'-11"),
# so a 10" × 10" exhaust goes as high as it can: 7'-4" sill, top 8'-2", 4" under the landing for the lintel and the louver
e1 = OP["E1"]; mid = (e1["span"][0] + e1["span"][1]) / 2
e1.update(span=[mid - 5, mid + 5], sill=88, height=10,
          position="10\" × 10\" as high as it goes: top 8'-2\", about 4\" under the mid landing outside (soffit 8'-6¼\")")
coffee_gap(G)
gap_n = six_seater(G)
kitchen_fixtures(G)
G["meta"]["option"] = "extended"
tv_gap = tv_shift(G)
bath_changes(G, "")
A = G["annotations"]
# store door D6 2'-0" toward NW (plan north), leaving 4'-0" of wall between it and S3 for the washing machine
d6 = OP["D6"]
d6["span"] = [v - 24 for v in d6["span"]]
for k in ("hinge", "leaf", "closed"):
    d6["swing"][k][1] -= 24
STORE_S = [w for w in G["walls"] if w["id"] == "S3"][0]["rect"][1]                 # store's south wall, inner face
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
# 3D: E1's height above the ground, marked on the outside of Wall D (under the mid landing); a plan label beside it
G["marks3d"] = [{"at": [-2, mid], "z": [0, e1["sill"], e1["sill"] + e1["height"]], "tick": [-8, 0],
                 "label": f"E1 exhaust: bottom {fi(e1['sill'])}, top {fi(e1['sill'] + e1['height'])} above ground"}]
A["texts"].append({"t": f"E1 10\" × 10\" · sill {fi(e1['sill'])}", "at": [-3.5, mid],
                   "size": 2.0, "weight": "bold", "color": "#1f5a85", "rot": -90})

pp = products_on_plan(G)
OP["MD"]["height"] = 96                            # main door 8'-0" high (the other doors stay 7'-0")
w2 = OP["W2"]; w2["span"] = [v - 18 for v in w2["span"]]          # W2 1'-6" toward the mandir
mand = [f for f in G["furniture"] if f["id"] == "pooja"][0]["parts"][0]["rect"]
w2["position"] = f"{fi(w2['span'][0] - KTE_X)} from P6 (KT-E), {fi(w2['span'][0] - mand[2])} from the mandir"
G["meta"]["title"] = f"2BHK EXTENDED · {fi(depth)} deep (kitchen + living +2'-0\")"
G["meta"]["legend_title"] = f"2BHK extended · {fi(depth)} deep · dog-leg stair on Wall D"
G["meta"]["upper_floors"] = [{"file": "layout_extended_floor1.json", "suffix": "_floor1", "name": "1st floor"}]
for t in A["texts"]:
    if t["t"].startswith("2BHK PLAN LAYOUT"):
        t["t"] = G["meta"]["title"]
house = 417 * depth / 144
summary_sub(G, [
    ("Built-up", "house 899 + stair block 166 = 1065 sq ft", f"house {house:.0f} + stair block 166 = {house + 166:.0f} sq ft"),
    ("Living", "10'-0\" × 12'-0\"", "10'-0\" × 14'-0\""),
    ("Living", "TV unit 4'-6\"", f"TV unit 4'-6\", {fi(tv_gap)} clear of the main door"),
    ("Living", "7-8 seats", "7-8 seats · coffee table 2'-0\" from the sofa"),
    ("Dining", "11'-0\" × 12'-0\"", "11'-0\" × 14'-0\""),
    ("Dining", "round table ø4'-0\", 4 seats", "round table ø5'-0\", 6 seats"),
    ("Dining", "3'-6\" to DL-S (Wall A) and KT-E (P6)", f"{fi(WALL_A_IN - 217.5 - 60)} to DL-S (Wall A), 3'-6\" to KT-E (P6)"),
    ("Dining", "4'-6\" to the MB-S / B2-S line", f"{fi(gap_n)} to the MB-S / B2-S line"),
    ("Kitchen", "L, 100 sq ft", f"L, {kit:.0f} sq ft"),
    ("Kitchen", "P6 6'-3\" screens the hob", "P6 8'-3\" screens the hob"),
    ("Stair block", "starts 10'-4½\" from the NW corner", "starts 12'-4½\" from the NW corner"),
    ("Store", "washing machine · door D6", "washing machine with 4'-0\" of wall by S3 · door D6"),
    ("Attached bath", "basin, WC, shower", "WC on P4, basin on P8, shower"),
    ("Attached bath", "exhaust E1 into the space under the stair", "exhaust E1 10\" × 10\" at a 7'-4\" sill, under the mid landing"),
    ("Common bath", "4'-6\" × 7'-6\"", "4'-6\" × 7'-9\""),
    ("Kitchen", "K2 hob under W1", "K2 4-burner hob and 90 cm chimney centred on W1, wall cabinets over K1 and K2 up to W1"),
    ("Kitchen", "K1 sink on Wall D", "K1 on Wall D: sink 2'-0\" × 1'-6\" (9\" deep) in the corner by P8, the dishwasher right after it"),
    ("Pooja", "facing north", "facing north · in 3D a Chicwoodz Sheesham mandir, 70 × 38 × 138 cm"),
    ("Common bath", "off the lobby (D4)", "off the lobby (D4) · WC 8\" clear of the basin"),
    ("Lobby", "4'-6\" × 4'-1½\"", "4'-6\" × 3'-10½\""),
    ("1st floor", "(see 2bhk_plan_layout_floor1.svg)", "(see 2bhk_extended_floor1.svg)"),
])
asm = G["legend"]["assumptions"]
asm[:] = [("Table ø5'-0\", 6 seats; chair zone ø9'-0\" with chairs pulled out 2'-0\"." if s_.startswith("Table ø4'-0\"") else
           "Exhausts E2 (2'-0\" wide) and E3 (1'-6\"): 1'-6\" high at a 5'-6\" sill. E1 10\" × 10\" at a 7'-4\" sill, top 8'-2\", "
           "about 4\" under the mid landing outside." if s_.startswith("Exhausts E1, E2") else s_) for s_ in asm]
asm[:0] = [EXT_NOTE, BATH_NOTE, KITCHEN_NOTE]
legend_products(G, pp)
G["legend"]["assumptions"] = [s_.replace("Doors 7'-0\" high.", "Doors 7'-0\" high; the main door MD 4'-0\" × 8'-0\".")
                              for s_ in G["legend"]["assumptions"]]

# ================================================================== 1st floor (stacked on the extended ground floor)
F1 = copy.deepcopy(load(os.path.join(ROOT, "regular", "layout_floor1.json")))
stretch(F1)
coffee_gap(F1)
gap1 = six_seater(F1)
kitchen_fixtures(F1)
F1["meta"]["option"] = "extended"
tv1 = tv_shift(F1)
bath_changes(F1, "1")
pp1 = products_on_plan(F1)
F1["meta"]["title"] = f"1ST FLOOR · EXTENDED · {fi(depth)} deep · independent 2BHK"
F1["meta"]["legend_title"] = f"1st floor · extended ({fi(depth)} deep) · independent 2BHK · stair continues to the roof"
F1["meta"]["floor"]["below"] = "layout_extended.json"
for t in F1["annotations"]["texts"]:
    if t["t"].startswith("1ST FLOOR PLAN"):
        t["t"] = F1["meta"]["title"]
summary_sub(F1, [("Unit", "the same rooms,", f"the same rooms (extended: kitchen and dining + living {fi(14 * 12)} deep),")])
F1["legend"]["assumptions"][:0] = [EXT_NOTE, BATH_NOTE, KITCHEN_NOTE,
                                   f"Dining table ø{fi(pp1['table'])} (6 chairs nest under it); TV unit {fi(pp1['md'] - pp1['tv'])} "
                                   "clear of the main door, as on the ground floor."]
legend_products(F1, pp1)

os.makedirs(OUT_DIR, exist_ok=True)
for name, data in (("layout_extended.json", G), ("layout_extended_floor1.json", F1)):
    with open(os.path.join(OUT_DIR, name), "w", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1))
print("wrote extended/layout_extended.json and extended/layout_extended_floor1.json",
      f"· house {fi(depth)} deep, {house:.0f} sq ft · kitchen {kit:.0f} sq ft")
