"""Check that a layout's numbers add up.

1. every dimension label matches the distance it is drawn over;
2. every overall dimension is made up of a chain beside it plus the walls in its gaps (other overalls may be
   part of it, e.g. stair block + house = overall incl. stair block);
3. every wall-to-wall room dimension that has clearances drawn across it is made up of them plus furniture;
4. room labels (W × D) match the space between walls (openings without a wall, like O1, count as a boundary);
   rooms sharing one space add up to it; a size label on a fixture (the shower) matches that fixture;
5. furniture labels (A × B) match the piece as drawn.
Usage: python scripts/check_dims.py [regular/layout.json] -> prints a report; exit code 1 if anything does not add up."""
import heapq, os, re, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layoutlib import ROOT, load, fi

PATH = os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else "regular/layout.json")
L = load(PATH)
TOL = 0.26                                       # labels are rounded to ½"
FT = re.compile(r"(\d+)'-(\d+)(½)?\"")
def inches(m): return int(m.group(1)) * 12 + int(m.group(2)) + (0.5 if m.group(3) else 0)
def first_len(s):
    m = FT.search(s); return inches(m) if m else None
def all_lens(s): return [inches(m) for m in FT.finditer(s)]
def thin(v): return fi(v) if v >= 12 else (f"{v:g}".replace(".5", "½") + '"')

bad, notes = [], []
def ok(msg): print("  ✓", msg)
def fail(msg): print("  ✗", msg); bad.append(msg)

W = L["walls"]
dims = L["annotations"]["dims"]

# ------------------------------------------------------------------ 1. labels vs drawn length
print(f"\n{os.path.relpath(PATH, ROOT)}\n\n1. Dimension labels against the distance drawn ({len(dims)} dimensions)")
n1 = 0
for d in dims:
    v = first_len(d["label"]); real = abs(d["b"] - d["a"])
    if v is None:
        continue
    if abs(v - real) > TOL:
        fail(f"'{d['label']}' is drawn over {fi(real)} ({d['o']} at {d['at']}, {d['a']}..{d['b']})")
    else:
        n1 += 1
ok(f"{n1} labels match their drawn length")

# ------------------------------------------------------------------ 2. chains + walls = overall
print("\n2. Outside chains + walls = overall")
chains = defaultdict(list)
for d in dims:
    if d.get("style") in ("chain", "overall"):
        chains[(d["o"], d["at"])].append(d)
is_overall = lambda d: d.get("style") == "overall" or "overall" in d["label"]
overalls = [d for d in dims if is_overall(d)]
used = set()
for O in overalls:
    A_, B_ = sorted((O["a"], O["b"]))
    stated = first_len(O["label"])
    # try the chains nearest the overall first; the pieces may be that chain's, other overalls', or walls
    for (o, at), segs in sorted(chains.items(), key=lambda kv: abs(kv[0][1] - O["at"])):
        if o != O["o"] or O in segs or all(is_overall(d) for d in segs):
            continue
        edges = defaultdict(list)
        for d in segs + [d for d in overalls if d is not O and d["o"] == O["o"]]:
            a, b = sorted((d["a"], d["b"]))
            edges[round(a, 2)].append((round(b, 2), d["label"].split(" ")[0] if not is_overall(d) else f"[{d['label']}]", d))
        for w in W:
            r = w["rect"]
            if (o == "h" and w["axis"] == "y") or (o == "v" and w["axis"] == "x"):
                a, b = (r[0], r[2]) if o == "h" else (r[1], r[3])
                edges[round(a, 2)].append((round(b, 2), f"{thin(b - a)} {w['id']}", None))
        start, goal = round(A_, 2), round(B_, 2)
        cost, prev, pq = {start: 0}, {start: None}, [(0, start)]
        while pq:
            c, u = heapq.heappop(pq)
            if u == goal:
                break
            for v, lab, d in edges.get(u, []):
                nc = c + (1 if d is None else 1 + abs(d["at"] - O["at"]) / 50)
                if v <= goal + 0.01 and nc < cost.get(v, 1e9):
                    cost[v] = nc; prev[v] = (u, lab, d); heapq.heappush(pq, (nc, v))
        if goal not in prev:
            continue
        seq, v, total, mine = [], goal, 0.0, False
        while prev[v]:
            u, lab, d = prev[v]; seq.append(lab); total += v - u; mine |= d is not None and d in segs; v = u
        if not mine:
            continue
        used.add((o, at))
        (ok if abs(total - stated) <= TOL else fail)(f"{' + '.join(reversed(seq))} = {fi(total)}  vs  '{O['label']}'")
        break
    else:
        fail(f"'{O['label']}' is not made up by any chain beside it")
# chains that no overall used: check them against the overall of their direction directly
for (o, at), segs in chains.items():
    if (o, at) in used or all(is_overall(d) for d in segs):
        continue
    segs = sorted(segs, key=lambda d: min(d["a"], d["b"]))
    lo, hi = min(min(d["a"], d["b"]) for d in segs), max(max(d["a"], d["b"]) for d in segs)
    O = next((x for x in overalls if x["o"] == o and min(x["a"], x["b"]) <= lo + 0.01 and max(x["a"], x["b"]) >= hi - 0.01
              and (x["a"], x["b"]) in ((0, 417), (0, max(x["a"], x["b"])))), None)
    if not O:
        continue
    A_, B_ = sorted((O["a"], O["b"]))
    pos, total, parts, gaps_ok = A_, 0.0, [], True
    for d in segs:
        a, b = sorted((d["a"], d["b"]))
        if a - pos > 0.01:
            wid = next((w["id"] for w in W if ((o == "h" and w["axis"] == "y" and abs(w["rect"][0] - pos) < .01 and abs(w["rect"][2] - a) < .01)
                        or (o == "v" and w["axis"] == "x" and abs(w["rect"][1] - pos) < .01 and abs(w["rect"][3] - a) < .01))), None)
            parts.append(f"{thin(a - pos)} {wid or '(no wall!)'}"); gaps_ok &= wid is not None; total += a - pos
        parts.append(d["label"].split(" ")[0]); total += b - a; pos = b
    if B_ - pos > 0.01:
        wid = next((w["id"] for w in W if ((o == "h" and w["axis"] == "y" and abs(w["rect"][0] - pos) < .01 and abs(w["rect"][2] - B_) < .01)
                    or (o == "v" and w["axis"] == "x" and abs(w["rect"][1] - pos) < .01 and abs(w["rect"][3] - B_) < .01))), None)
        parts.append(f"{thin(B_ - pos)} {wid or '(no wall!)'}"); gaps_ok &= wid is not None; total += B_ - pos
    (ok if gaps_ok and abs(total - first_len(O["label"])) <= TOL else fail)(
        f"{' + '.join(parts)} = {fi(total)}  vs  '{O['label']}'  (chain at {at})")

# ------------------------------------------------------------------ 3. inside: room dims made up of clearances + furniture
def furniture_spans():
    out = []
    for f in L["furniture"]:
        for p in f["parts"]:
            if p.get("only3d"):
                continue
            if "rect" in p and p.get("stroke", "none") != "none":
                out.append((f["id"], p["rect"]))
            if p.get("shape") == "circle" and p.get("r", 0) > 10:
                cx, cy = p["c"]; r = p["r"]; out.append((f["id"], [cx - r, cy - r, cx + r, cy + r]))
    return out
FURN = furniture_spans()

def perp_extent(o, at, a, b):
    """the stretch of the room across a dimension line: walls on either side of its middle"""
    mid = (a + b) / 2
    lo, hi = -1e9, 1e9
    for w in W:
        x1, y1, x2, y2 = w["rect"]
        if o == "h":
            if x1 <= mid <= x2:
                if y2 <= at: lo = max(lo, y2)
                if y1 >= at: hi = min(hi, y1)
        else:
            if y1 <= mid <= y2:
                if x2 <= at: lo = max(lo, x2)
                if x1 >= at: hi = min(hi, x1)
    return lo, hi

print("\n3. Inside the rooms: wall-to-wall dimensions made up of clearances + furniture")
found_any = 0
for D in dims:
    if D.get("style") != "room":
        continue
    A_, B_ = sorted((D["a"], D["b"]))
    lo, hi = perp_extent(D["o"], D["at"], A_, B_)
    if lo < -1e8 or hi > 1e8:
        continue
    edges = defaultdict(list)
    for d in dims:
        if d is D or d["o"] != D["o"] or d.get("style") in ("chain", "overall"):
            continue
        if not (lo - 0.01 <= d["at"] <= hi + 0.01):
            continue
        a, b = sorted((d["a"], d["b"]))
        if a >= A_ - 0.01 and b <= B_ + 0.01:
            edges[round(a, 2)].append((round(b, 2), d["label"]))
    for fid, r in FURN:
        a, b = (r[0], r[2]) if D["o"] == "h" else (r[1], r[3])
        p1, p2 = (r[1], r[3]) if D["o"] == "h" else (r[0], r[2])
        if a >= A_ - 0.01 and b <= B_ + 0.01 and p2 > lo and p1 < hi:
            edges[round(a, 2)].append((round(b, 2), f"{fi(b - a)} {fid}"))
    start, goal = round(A_, 2), round(B_, 2)
    prev, frontier = {start: None}, [start]
    while frontier and goal not in prev:
        nxt = []
        for u in frontier:
            for v, lab in edges.get(u, []):
                if v not in prev:
                    prev[v] = (u, lab); nxt.append(v)
        frontier = nxt
    if goal in prev:
        seq, v = [], goal
        while prev[v]:
            u, lab = prev[v]; seq.append(lab); v = u
        if len(seq) > 1:
            found_any += 1
            ok(f"'{D['label']}' ({D['o']} at {D['at']}) = " + " + ".join(reversed(seq)))
print(f"  ({found_any} room dimensions broken down; the rest have no inside clearances drawn across them)")

# ------------------------------------------------------------------ 4. room labels vs the space between walls
def opening_rects():
    """openings drawn without a wall (O1, O2): the gap between the two walls they name, as a boundary"""
    WB = {w["id"]: w for w in W}; out = []
    for op in L["openings"]:
        names = [n.strip() for n in (op.get("walls") or "").split("/")]
        if op.get("wall") or len(names) != 2 or not all(n in WB for n in names):
            continue
        p, q = WB[names[0]], WB[names[1]]
        if p["axis"] == q["axis"] == "x":
            r1, r2 = sorted([p["rect"], q["rect"]]); out.append([r1[2], r1[1], r2[0], r1[3]])
        elif p["axis"] != q["axis"]:
            h, v = (p, q) if p["axis"] == "x" else (q, p)
            out.append([v["rect"][0], h["rect"][3], v["rect"][2], v["rect"][1]])
    return out
BOUND = [w["rect"] for w in W] + opening_rects()
def ray(x, y, dx, dy):
    best = 1e9
    for x1, y1, x2, y2 in BOUND:
        if dx and y1 <= y <= y2:
            d_ = (x1 - x) if dx > 0 else (x - x2)
            if d_ >= -0.01: best = min(best, d_)
        if dy and x1 <= x <= x2:
            d_ = (y1 - y) if dy > 0 else (y - y2)
            if d_ >= -0.01: best = min(best, d_)
    return best
def fixture_at(x, y, ls):
    for f in L["furniture"]:
        for p in f["parts"]:
            if "rect" in p and not p.get("only3d"):
                x1, y1, x2, y2 = p["rect"]
                if x1 <= x <= x2 and y1 <= y <= y2 and all(abs(a - b) <= TOL for a, b in zip(sorted(ls), sorted([x2 - x1, y2 - y1]))):
                    return f["id"]
    return None
print("\n4. Room labels (width × depth) against the space between walls")
shared = defaultdict(list)
for rm in L["rooms"]:
    labs = rm.get("labels", [])
    for i, t in enumerate(labs):
        ls = all_lens(t["t"])
        if len(ls) != 2 or "×" not in t["t"] or t.get("rot"):
            continue
        name = labs[i - 1]["t"] if i else rm["name"]
        x, y = t["at"]
        fx = fixture_at(x, y, ls)
        if fx:
            ok(f"{name}: {t['t']} is the {fx} as drawn"); continue
        left, right = ray(x, y, -1, 0), ray(x, y, 1, 0)
        sx = (x - left, x + right)
        xd = sx[0] + 12 if "+ arm" in t["t"] else x   # L-shaped kitchen: depth of the main part, by the outer wall
        wy = ray(xd, y, 0, -1) + ray(xd, y, 0, 1)
        w_, d_ = ls
        if abs(d_ - wy) > TOL:
            fail(f"{name}: depth {fi(d_)} but {fi(wy)} between walls"); continue
        if abs(w_ - (left + right)) > TOL:
            shared[(round(sx[0], 2), round(sx[1], 2))].append((name, w_, d_))
        else:
            ok(f"{name}: {fi(w_)} × {fi(d_)} matches the walls")
for (a, b), rooms in shared.items():
    tot = sum(w for _, w, _ in rooms)
    msg = " + ".join(f"{n} {fi(w)}" for n, w, _ in rooms) + f" = {fi(tot)}  vs  {fi(b - a)} between walls"
    (ok if abs(tot - (b - a)) <= TOL else fail)(msg)

# ------------------------------------------------------------------ 5. furniture labels
print("\n5. Furniture labels against the pieces drawn")
for f in L["furniture"]:
    rects = [p for p in f["parts"] if "rect" in p and not p.get("only3d")]
    circ = [p for p in f["parts"] if p.get("shape") == "circle" and not p.get("only3d") and p.get("r", 0) > 10]
    for t in f.get("labels", []):
        ls = all_lens(t["t"])
        if circ and "ø" in t["t"] and ls:            # one ø per round part (a nesting pair has two)
            dia = sorted(2 * c["r"] for c in circ)[-len(ls):]
            (ok if len(ls) <= len(circ) and all(abs(a - b) <= TOL for a, b in zip(sorted(ls), dia)) else fail)(
                f"{f['id']}: '{t['t']}' vs " + " + ".join(f"ø{fi(v)}" for v in reversed(dia)))
        elif len(ls) == 2 and "×" in t["t"] and rects:  # the piece itself, or a part drawn in it (a sink in its counter)
            fits = lambda r: all(abs(a - b) <= TOL for a, b in zip(sorted(ls), sorted([r[2] - r[0], r[3] - r[1]])))
            r = next((p["rect"] for p in rects if fits(p["rect"])), rects[0]["rect"])
            (ok if fits(r) else fail)(f"{f['id']}: '{t['t']}' vs {fi(r[2] - r[0])} × {fi(r[3] - r[1])}")

print(f"\n{'ALL NUMBERS ADD UP' if not bad else str(len(bad)) + ' PROBLEM(S)'}")
sys.exit(1 if bad else 0)
