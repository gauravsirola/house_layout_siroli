"""Place real products (scripts/amazon_catalog.json) in the 3D model, at their listed sizes, and style the rooms.

For each furniture piece of a layout that has a product, work out the product's own footprint:
- its back goes against the wall the plan piece stands against (the side of the plan footprint touching a wall);
- along that wall it keeps to a corner if the plan piece sits in one, else it is centred on the plan piece;
- the sofa (an L or U sectional) sits in the corner of the plan sofa, its back on the plan's long arm; the coffee table
  keeps the plan's gaps to the sofa fronts (in a U: centred, 2'-0" from the back seats);
- a round table keeps the plan table's centre (the product nearest the plan's diameter is used);
- the TV is wall-mounted over its unit.
Wardrobes and kitchen units are made to measure, so they are drawn at the plan's size (not products).
The extended option is also styled (decorate): art, plants, rugs, curtains and blinds, lights, a TV feature wall,
a backdrop for the mandir, mirrors over the basins, kitchen tiles; generic items, sized as a designer would.
The plan drawings are not changed. furnish(L) returns {"models", "replace", "hide"} for gen_3d.py."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
CAT = json.load(open(os.path.join(HERE, "amazon_catalog.json"), encoding="utf-8"))
P = CAT["products"]


def size(pid):
    """(width along the wall, depth out from it, height) in inches; round tables give (dia, dia, H)."""
    p = P[pid]
    d = p.get("in") or {k: v / 2.54 for k, v in p["cm"].items()}
    if "Dia" in d:
        return d["Dia"], d["Dia"], d["H"]
    if "L" in d:                                   # beds: L runs out from the headboard wall, W along it
        return d["W"], d["L"], d["H"]
    return d["W"], d["D"], d["H"]


def footprint(f):
    for p in f["parts"]:
        if "rect" in p and not p.get("only3d"):
            return p["rect"]
    return None


def touching(L, R):
    """sides of R lying against a wall: {side: contact length}"""
    x1, y1, x2, y2 = R
    out = {}
    for w in L["walls"]:
        a1, b1, a2, b2 = w["rect"]
        ox = min(x2, a2) - max(x1, a1); oy = min(y2, b2) - max(y1, b1)
        for side, hit, ov in (("N", abs(b2 - y1) < 0.6, ox), ("S", abs(b1 - y2) < 0.6, ox),
                              ("W", abs(a2 - x1) < 0.6, oy), ("E", abs(a1 - x2) < 0.6, oy)):
            if hit and ov > 2:
                out[side] = max(out.get(side, 0), ov)
    return out


def against(R, back, w, d, ends):
    """footprint of a w × d product with its back on side `back` of R; along the wall it keeps to a touching end"""
    x1, y1, x2, y2 = R
    if back in "NS":
        u0 = x1 if "W" in ends else (x2 - w if "E" in ends else (x1 + x2 - w) / 2)
        return [u0, y1, u0 + w, y1 + d] if back == "N" else [u0, y2 - d, u0 + w, y2]
    u0 = y1 if "N" in ends else (y2 - w if "S" in ends else (y1 + y2 - w) / 2)
    return [x1, u0, x1 + d, u0 + w] if back == "W" else [x2 - d, u0, x2, u0 + w]


def model(pid, rect, back, h, **extra):
    p = P[pid]
    return {"product": pid, "type": p["type"], "name": p["name"], "short": p.get("short", p["name"]), "url": p["url"],
            "color": p["color"],
            "rect": [round(v, 2) for v in rect], "back": back, "h": round(h, 2), **extra}


def custom(kind, name, rect, back, h, color, piece, **extra):
    """a made-to-measure item: drawn at the plan's size, no product link"""
    return {"product": kind, "type": kind, "name": name, "short": "", "url": "", "color": color,
            "rect": [round(v, 2) for v in rect], "back": back, "h": round(h, 2), "piece": piece, **extra}


def furnish(L, ground=True):
    F = {f["id"]: f for f in L["furniture"]}
    models, replace, hide = [], [], []
    sofa_front, sofa_u = None, None
    # L sofa: one sectional in the corner of the plan sofa, the long side on the plan's long arm, the lounger on the short
    if "l_sofa" in F and "l_sofa" in CAT["pieces"]:
        pts = next(p["pts"] for p in F["l_sofa"]["parts"] if p.get("shape") == "poly")
        cx, cy = max(x for x, _ in pts), min(y for _, y in pts)
        pid = CAT["pieces"]["l_sofa"]
        d = P[pid].get("in") or {k: v / 2.54 for k, v in {**P[pid]["cm"], **P[pid].get("assumed_cm", {})}.items()}
        models.append(model(pid, [cx - d["L"], cy, cx, cy + d["C"]], "N", d["H"], piece="l_sofa", chaise="E",
                            depth=round(d["D"], 2), seat=round(d["seat"], 2), sofabed=P[pid].get("sofabed", False),
                            **{k: d[k] for k in ("seat_w", "arm") if k in d}))
        sofa_front = (cy + d["D"], cx - d["D"])        # front line of the long side (y), of the lounger (x)
        sofa_u = (cx - d["L"] / 2) if P[pid]["type"] == "sofa_u" else None   # a U: the coffee table goes in its middle
        replace.append("l_sofa")
    pieces = dict(CAT["pieces"])
    if L["meta"].get("option") == "extended":        # pieces placed only in the extended option (the hall mandir)
        pieces.update(CAT.get("pieces_extended", {}))
    for pid_key, pid in pieces.items():
        if pid_key not in F or pid_key == "l_sofa":
            continue
        f = F[pid_key]
        if pid_key == "dining_table":                 # the round product nearest the plan's size, on the plan's centre
            c = next(p for p in f["parts"] if p.get("shape") == "circle")
            best = min(pid, key=lambda q: abs(size(q)[0] - 2 * c["r"]))
            dia, _, h = size(best)
            models.append(model(best, [c["c"][0] - dia / 2, c["c"][1] - dia / 2, c["c"][0] + dia / 2, c["c"][1] + dia / 2],
                                "N", h, piece=pid_key, round=True, nested=P[best].get("nested_chairs", 0)))
            replace.append(pid_key); continue
        if pid_key == "study_chair":                  # free-standing: at its plan spot, its back as the plan says
            c = next(p for p in f["parts"] if p.get("shape") == "circle"); w, d, h = size(pid)
            models.append(model(pid, [c["c"][0] - w / 2, c["c"][1] - d / 2, c["c"][0] + w / 2, c["c"][1] + d / 2],
                                f.get("back3d", "N"), h, piece=pid_key))
            replace.append(pid_key); continue
        R = footprint(f)
        if pid_key == "coffee_table" and sofa_front and sofa_u is not None and P[pid].get("set"):
            # nesting round tables in the U: the big one centred, 2'-0" from the back seats; the small one half under it,
            # slid out toward the TV
            big, small = [{k: v / 2.54 for k, v in q.items()} for q in P[pid]["set"]]
            r1, r2 = big["Dia"] / 2, small["Dia"] / 2
            cyb = sofa_front[0] + 24 + r1; cys = cyb + 14
            models.append(model(pid, [sofa_u - r1, cyb - r1, sofa_u + r1, cyb + r1], "N", big["H"], piece=pid_key, round=True))
            models.append(model(pid, [sofa_u - r2, cys - r2, sofa_u + r2, cys + r2], "N", small["H"], piece=pid_key, round=True,
                                nolink=True))
            replace.append(pid_key); continue
        if R is None:
            continue
        if pid_key == "coffee_table" and sofa_front and sofa_u is not None:   # in the U, 2'-0" from the back seats
            w, d, h = size(pid)
            models.append(model(pid, [sofa_u - w / 2, sofa_front[0] + 24, sofa_u + w / 2, sofa_front[0] + 24 + d], "N", h, piece=pid_key))
            replace.append(pid_key); continue
        if pid_key == "coffee_table" and sofa_front:  # 2'-0" from both sofa fronts
            w, d, h = size(pid)
            y0 = sofa_front[0] + 24; x1_ = sofa_front[1] - 24
            models.append(model(pid, [x1_ - w, y0, x1_, y0 + d], "N", h, piece=pid_key))
            replace.append(pid_key); continue
        touch = touching(L, R)
        if not touch:
            continue
        back = max(touch, key=touch.get)
        ends = [s for s in touch if s != back]
        if pid_key == "tv_living":                    # the unit against its wall, the TV on a wall mount above it
            unit, tv = pid
            w, d, h = size(unit)
            ur = against(R, back, w, d, ends)
            models.append(model(unit, ur, back, h, piece=pid_key))
            tw, td, th = size(tv)
            mx, my = (ur[0] + ur[2]) / 2, (ur[1] + ur[3]) / 2
            gap = 1.25                                # bracket: the panel's back 1¼" off the wall
            if back in "NS":
                yb = ur[3] - gap - td if back == "S" else ur[1] + gap
                tr = [mx - tw / 2, yb, mx + tw / 2, yb + td]
            else:
                xb = ur[2] - gap - td if back == "E" else ur[0] + gap
                tr = [xb, my - tw / 2, xb + td, my + tw / 2]
            models.append(model(tv, tr, back, th, piece=pid_key, z0=round(h + 4, 2), wall=True))
            replace.append(pid_key); continue
        w, d, h = size(pid)
        models.append(model(pid, against(R, back, w, d, ends), back, h, piece=pid_key))
        replace.append(pid_key)
    # made to measure: wardrobes (sliding shutters) and the kitchen's base units, at the plan's size
    for fid, f in F.items():
        if fid.startswith("wardrobe"):
            R = footprint(f); touch = touching(L, R)
            if not R or not touch:
                continue
            z = next((p["z"] for p in f["parts"] if p.get("rect") == R and p.get("z")), [0, 84])
            colour = "#d9d1c5" if "master" in fid else "#cdb896"
            models.append(custom("wardrobe_custom", "Wardrobe, made to measure (sliding shutters)", R,
                                 max(touch, key=touch.get), z[1], colour, fid))
            replace.append(fid)
    if "bar_unit" in F:                               # bar unit: bottles below, glass shelves and a glass cabinet above
        R = footprint(F["bar_unit"])
        models.append(custom("bar", "Bar unit, made to measure", R, "N", 36, "#6b4a2f", "bar_unit"))
        replace.append("bar_unit")
    for fid in ("k1_sink_counter", "k2_hob_counter"):
        if fid in F:
            p0 = F[fid]["parts"][0]; R = p0["rect"]; touch = touching(L, R)
            if touch:
                back = max(touch, key=touch.get); o = R[1] if back in "WE" else R[0]
                gaps = [[a - o, b - o] for a, b in L.get("counter_gaps", {}).get(fid, [])]   # appliances standing in the run
                models.append(custom("counter", "Kitchen base units, made to measure (quartz top)", R,
                                     back, p0["z"][1], "#6f8a76", fid, top="#efece6", gaps=gaps))
                hide.append([fid, 0])
    # kitchen fixtures set by the layout (hob, chimney, sink) and the wall cabinets it assumes
    for fx in L.get("fixtures3d", []):
        w, d, h = size(fx["product"])
        extra = {k: fx[k] for k in ("duct",) if k in fx}
        models.append(model(fx["product"], fx["rect"], fx["back"], h, piece=fx.get("piece", fx["product"]), z0=fx["z0"], **extra))
    for cb in L.get("cabinets3d", []):
        models.append(custom("cabinet", "Wall cabinets, made to measure", cb["rect"], cb["back"], cb["z"][1] - cb["z"][0],
                             "#ebe7df", "cabinets", z0=cb["z"][0]))
    if L["meta"].get("option") == "extended":
        models += decorate(L, models, ground)
    return {"models": models, "replace": replace, "hide": hide}


# ------------------------------------------------------------------ styling (extended option)
# Palette: warm contemporary. Mint sofa, sheesham and walnut wood, oatmeal linen, terracotta and mustard accents,
# brass, cane, plenty of green.
def deco(dtype, rect, back="N", h=1.0, z0=0.0, **kw):
    return {"product": "decor", "type": "d_" + dtype, "name": dtype, "short": "", "url": "", "color": kw.pop("color", "#888888"),
            "rect": [round(v, 2) for v in rect], "back": back, "h": round(h, 2), "z0": round(z0, 2), "piece": "decor", **kw}


def wall_face(L, x, y, d):
    """the nearest wall face seen from (x, y) looking N/S/E/W: (coordinate, wall)"""
    best = None
    for w in L["walls"]:
        a1, b1, a2, b2 = w["rect"]
        if d in "NS":
            if not a1 - 0.01 <= x <= a2 + 0.01:
                continue
            c = b2 if d == "N" else b1; dist = y - c if d == "N" else c - y
        else:
            if not b1 - 0.01 <= y <= b2 + 0.01:
                continue
            c = a2 if d == "W" else a1; dist = x - c if d == "W" else c - x
        if dist >= -0.01 and (best is None or dist < best[0]):
            best = (dist, c, w)
    return (best[1], best[2]) if best else (None, None)


def room_box(L, x, y):
    return [wall_face(L, x, y, "W")[0], wall_face(L, x, y, "N")[0], wall_face(L, x, y, "E")[0], wall_face(L, x, y, "S")[0]]


def overlaps(a, b, pad=0):
    return a[0] < b[2] + pad and b[0] < a[2] + pad and a[1] < b[3] + pad and b[1] < a[3] + pad


def windows_of(L, box, skip=()):
    """windows in the room box: (opening, back side, face coordinate)"""
    W = {w["id"]: w for w in L["walls"]}
    out = []
    for o in L["openings"]:
        if o.get("type") != "window" or not o.get("span") or o["id"] in skip:
            continue
        w = W.get(o.get("wall"))
        if not w:
            continue
        a1, b1, a2, b2 = w["rect"]; s, e = o["span"]; m = (s + e) / 2
        if a2 - a1 > b2 - b1:                        # wall along x: the window's span is in x
            if not box[0] - 1 < m < box[2] + 1:
                continue
            if abs(b1 - box[3]) < 1: out.append((o, "S", b1))
            elif abs(b2 - box[1]) < 1: out.append((o, "N", b2))
        else:
            if not box[1] - 1 < m < box[3] + 1:
                continue
            if abs(a1 - box[2]) < 1: out.append((o, "E", a1))
            elif abs(a2 - box[0]) < 1: out.append((o, "W", a2))
    return out


def on_wall(back, face, a, b, t):
    """plan rect of something t deep on the wall face, spanning a..b along it"""
    return {"N": [a, face, b, face + t], "S": [a, face - t, b, face], "W": [face, a, face + t, b], "E": [face - t, a, face, b]}[back]


def decorate(L, models, ground=True):
    M = {}
    for m in models:
        M.setdefault(m["piece"], []).append(m)
    out = []
    add = lambda *a, **k: out.append(deco(*a, **k))
    taken = [m["rect"] for m in models if m["type"] not in ("cabinet",)]
    doors = [o for o in L["openings"] if o.get("type") == "door"]
    fx_rects = [m["rect"] for m in models if m["type"] == "chimney"]
    W = {w["id"]: w for w in L["walls"]}

    def window_treatment(box, kind, colour):
        for o, back, face in windows_of(L, box):
            s, e = o["span"]
            if any(overlaps(on_wall(back, face, s, e, 30), r) for r in fx_rects):
                continue                              # the kitchen window behind the chimney: nothing on it
            head = o["sill"] + o["height"]
            if kind == "drape":                       # floor-length, the rod 8" above the window, stacked 10" past it
                add("curtain", on_wall(back, face, s - 11, e + 11, 5), back, head + 8, 0.5, color=colour)
            else:                                     # a roman blind over the window, two-thirds raised
                add("roman", on_wall(back, face, s - 2, e + 2, 3), back, 6 + (head - o["sill"]) / 3, head + 6 - (6 + (head - o["sill"]) / 3), color=colour)

    # ---- living: art over the sofa, palm by the window end, reading lamp, rug, blinds
    if "l_sofa" in M:
        s = M["l_sofa"][0]; x1, y1, x2, y2 = s["rect"]; D = s["depth"]
        c = (x1 + x2) / 2
        for i, (fw, seed) in enumerate(((20, 3), (20, 5), (20, 8))):   # a triptych, 2/3 of the sofa's length
            u = c + (i - 1) * 23
            add("art", [u - fw / 2, y1, u + fw / 2, y1 + 1.5], "N", 28, 44, art="arches", seed=seed, frame="#3a2a1d")
        # a tall fiddle-leaf fig at the arm end (it also screens the living area from the dining), the reading lamp
        # at the chaise end by the window
        add("plant", [x1 - 18, y1 + 3, x1 - 3, y1 + 18], h=72, kind="fiddle", pot="#c8a878")
        add("floor_lamp", [x2 - 15, y2 + 3, x2 - 3, y2 + 15], h=62)
        if "coffee_table" in M:
            ct = M["coffee_table"][0]; r = ct["rect"]
            rx2 = (r[0] + r[2]) / 2 + 42 if s["type"] == "sofa_u" else min((r[0] + r[2]) / 2 + 42, x2 - D - 1)
            add("rug", [rx2 - 84, y1 + D - 8, rx2, y1 + D + 52], h=0.45, pattern="dhurrie")
            add("tray", [r[0] + 6, r[1] + 4, r[0] + 22, r[1] + 14], h=1.2, z0=ct["h"])
        box = room_box(L, c, y2 + 20)
        window_treatment(box, "roman", "#ddd2bf")
    # ---- TV wall: fluted walnut panel behind the TV, a snake plant at its side
    tvs = [m for m in M.get("tv_living", []) if m["type"] == "tv"]
    units = [m for m in M.get("tv_living", []) if m["type"] == "tv_unit"]
    if tvs and units:
        tv, un = tvs[0], units[0]; back = un["back"]; r = un["rect"]
        if back in "NS":
            face = r[3] if back == "S" else r[1]; c = (tv["rect"][0] + tv["rect"][2]) / 2
            wall = wall_face(L, c, face + (-1 if back == "S" else 1), "S" if back == "S" else "N")[1]
            ops = [o["span"] for o in L["openings"] if o.get("wall") == (wall or {}).get("id")]
            a, b = c - 32, c + 32
            for s_, e_ in ops:                        # keep 4" clear of the openings on that wall
                if e_ + 4 > a and s_ < c: a = max(a, e_ + 4)
                if s_ - 4 < b and e_ > c: b = min(b, s_ - 4)
            add("panel", on_wall(back, face, a, b, 0.9), back, 96, 0, kind="fluted", color="#6b4a2f")
            pr = [b + 1, face - 12, b + 11, face - 2] if back == "S" else [b + 1, face + 2, b + 11, face + 12]
            if not any(s_ - 1 < pr[2] and pr[0] < e_ + 1 for s_, e_ in ops):
                add("plant", pr, h=38, kind="snake", pot="#2f2f2f")
    # ---- mandir: warm lime-plaster backdrop, marigold garland
    if "pooja" in M:
        mr = M["pooja"][0]; r = mr["rect"]; back = mr["back"]
        if back in "NS":
            face = r[3] if back == "S" else r[1]
            west = wall_face(L, r[0] + 1, (r[1] + r[3]) / 2, "W")[0]
            a = max(r[0] - 5, west if west is not None else r[0] - 5)
            wl = wall_face(L, (r[0] + r[2]) / 2, face - (1 if back == "S" else -1), "S" if back == "S" else "N")[1]
            b = min([r[2] + 5] + [o["span"][0] - 4 for o in L["openings"]          # stop short of the next window on that wall
                                  if wl and o.get("wall") == wl["id"] and o.get("span") and o["span"][0] >= r[2]])
            add("panel", on_wall(back, face, a, b, 0.6), back, 96, 0, kind="lime", color="#d6ad6a")
            add("garland", on_wall(back, face, r[0] + 1, r[2] - 1, 2.5), back, 10, mr["h"] + 4)
    # ---- dining: cane pendant, centrepiece, a landscape on the wall beside the table
    if "dining_table" in M:
        t = M["dining_table"][0]; x1, y1, x2, y2 = t["rect"]; cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        add("pendant", [cx - 10, cy - 10, cx + 10, cy + 10], h=12, z0=t["h"] + 32, ceiling=L["levels"]["ceiling"])
        add("vase", [cx - 4, cy - 4, cx + 4, cy + 4], h=16, z0=t["h"])
        face, w = wall_face(L, cx, cy, "W")
        if w and cx - face < 90:
            lo, hi = w["rect"][1], w["rect"][3]
            yc = min(max(cy, lo + 24), hi - 24)
            if hi - lo > 50:
                add("art", [face, yc - 20, face + 1.5, yc + 20], "W", 28, 46, art="horizon", seed=11, frame="#c9a25a")
    # ---- bedrooms: art over the headboard, floating bedsides with lamps, rug, curtains, a plant
    for piece, art, drape, plant in (("bed_master", "abstract", "#d8ccb8", "leafy"), ("bed_2", "botanical", "#b9c6b1", "fiddle")):
        if piece not in M:
            continue
        b = M[piece][0]; x1, y1, x2, y2 = b["rect"]; cx = (x1 + x2) / 2
        if b["back"] != "N":
            continue
        if art == "botanical":
            for u in (cx - 13, cx + 13):
                add("art", [u - 11, y1, u + 11, y1 + 1.5], "N", 30, 44, art=art, seed=int(u), frame="#c9a25a")
        else:
            add("art", [cx - 24, y1, cx + 24, y1 + 1.5], "N", 30, 44, art=art, seed=17, frame="#2b2b2b")
        box = room_box(L, cx, (y1 + y2) / 2)
        for r in ([x1 - 16, y1, x1 - 2, y1 + 12], [x2 + 2, y1, x2 + 16, y1 + 12]):
            if box[0] is not None and r[0] >= box[0] and r[2] <= box[2] and not any(overlaps(r, t) for t in taken):
                add("bedside", r, "N", 6, 18)
        add("rug", [cx - 48, y1 + 46, cx + 48, y1 + 110], h=0.45, pattern="border", color="#cdbfa9")
        window_treatment(box, "drape", drape)
        if None not in box:                           # a plant in a free corner, clear of the doors' swings
            cands = [[box[0] + 3, box[3] - 15, box[0] + 15, box[3] - 3], [box[2] - 15, box[3] - 15, box[2] - 3, box[3] - 3],
                     [box[0] + 3, box[1] + 3, box[0] + 15, box[1] + 15], [box[2] - 15, box[1] + 3, box[2] - 3, box[1] + 15]]
            busy = taken + [o["rect"] for o in out if o["type"] in ("d_bedside", "d_curtain")]
            cands = [r for r in cands if not any(overlaps(r, t, 2) for t in busy)]
            def door_dist(r):
                ds = []
                for o in doors:
                    w = W.get(o.get("wall"))
                    if not w:
                        continue
                    a1, b1, a2, b2 = w["rect"]; m = (o["span"][0] + o["span"][1]) / 2
                    p = (m, (b1 + b2) / 2) if a2 - a1 > b2 - b1 else ((a1 + a2) / 2, m)
                    if box[0] - 6 <= p[0] <= box[2] + 6 and box[1] - 6 <= p[1] <= box[3] + 6:
                        ds.append(((p[0] - (r[0] + r[2]) / 2) ** 2 + (p[1] - (r[1] + r[3]) / 2) ** 2) ** 0.5
                                  - (o["span"][1] - o["span"][0]))
                return min(ds) if ds else 999
            cands = [r for r in cands if door_dist(r) > 8]
            if cands:
                add("plant", max(cands, key=door_dist), h=50, kind=plant, pot="#efece6")
    # ---- baths: a round mirror over each basin
    for piece in ("ab_basin", "cb_basin"):
        if piece in M:
            bs = M[piece][0]; r = bs["rect"]; back = bs["back"]
            face = {"N": r[1], "S": r[3], "W": r[0], "E": r[2]}[back]
            u = (r[0] + r[2]) / 2 if back in "NS" else (r[1] + r[3]) / 2
            add("mirror", on_wall(back, face, u - 10, u + 10, 1.2), back, 20, 44)
    # ---- kitchen: subway-tile backsplash on the walls behind the counters, up to the wall cabinets
    spans = {}
    for m in models:
        if m["type"] != "counter":
            continue
        for side, _ in touching(L, m["rect"]).items():
            r = m["rect"]
            face = {"N": r[1], "S": r[3], "W": r[0], "E": r[2]}[side]
            a, b = (r[0], r[2]) if side in "NS" else (r[1], r[3])
            k = (side, round(face, 2)); lo, hi = spans.get(k, (a, b)); spans[k] = (min(lo, a), max(hi, b))
    top = min([m["z0"] for m in models if m["type"] == "cabinet"] or [54])
    for (side, face), (a, b) in spans.items():
        cuts = []
        for o in L["openings"]:
            w = W.get(o.get("wall"))
            if not w or not o.get("span"):
                continue
            a1, b1, a2, b2 = w["rect"]
            wf = {"N": b2, "S": b1, "W": a2, "E": a1}[side]
            if abs(wf - face) < 0.6 and o["span"][0] < b and o["span"][1] > a and o.get("sill", 0) < top:
                cuts.append((o["span"][0], o["span"][1], o.get("sill", 0)))
        pos = a
        for s_, e_, sill in sorted(cuts) + [(b, b, top)]:
            if s_ > pos:
                add("tiles", on_wall(side, face, pos, s_, 0.4), side, top - 34, 34)
            if sill > 34 and e_ > s_:
                add("tiles", on_wall(side, face, max(s_, a), min(e_, b), 0.4), side, sill - 34, 34)
            pos = max(pos, e_)
    # ---- entrance (ground floor): coir mat and two tall planters outside the main door
    if ground and "MD" in {o["id"] for o in L["openings"]}:
        md = next(o for o in L["openings"] if o["id"] == "MD"); w = W.get(md.get("wall"))
        if w:
            a1, b1, a2, b2 = w["rect"]; s_, e_ = md["span"]
            outer = [x["rect"] for x in L["walls"] if x["id"].startswith("Wall ")]
            if a2 - a1 > b2 - b1 and outer and b2 >= max(r[3] for r in outer) - 0.5:   # on the south outer wall
                add("doormat", [s_ + 6, b2 + 1, e_ - 6, b2 + 19], h=0.6)
                for r in ([s_ - 15, b2 + 2, s_ - 3, b2 + 14], [e_ + 3, b2 + 2, e_ + 15, b2 + 14]):
                    add("plant", r, h=52, kind="palm", pot="#2f2f2f")
    return out


if __name__ == "__main__":                        # report: python scripts/furnish3d.py extended/layout_extended.json
    import sys
    sys.path.insert(0, HERE)
    from layoutlib import ROOT, load, fi
    L = load(os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else "regular/layout.json"))
    for m in furnish(L)["models"]:
        x1, y1, x2, y2 = m["rect"]
        print(f"{m['piece']:<16} {fi(x2 - x1)} × {fi(y2 - y1)} × {fi(m['h'])} high  back {m['back']}  {m['name'][:60]}")
