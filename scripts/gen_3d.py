"""Build house3d.html (three.js 3D model) from layout.json, the floors above it and the ground plan SVG.
The JSON and SVG are embedded so the page also works when opened straight from disk;
when served over http (e.g. VS Code Live Server) the page loads the live layout files instead.
Floors above come from layout.json meta.upper_floors (e.g. layout_floor1.json) and are stacked
one floor_to_floor apart.
Usage: python scripts/gen_3d.py [out.html]"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layoutlib import ROOT, LAYOUT, load

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "house3d.html")
SVG_PATH = os.path.join(ROOT, os.environ.get("PLAN_SVG", "2bhk_plan_layout.svg"))

def js_literal(value):
    # JSON is valid JS; escape "</" so nothing can close the <script> tag early.
    return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")

with open(os.path.join(HERE, "house3d_template.html"), encoding="utf-8") as f:
    html = f.read()
L = load()
HERE_L = os.path.dirname(LAYOUT)                 # floors above sit next to the layout file
upper = [{"file": u["file"], "layout": load(os.path.join(HERE_L, u["file"]))}
         for u in L["meta"].get("upper_floors", []) if os.path.exists(os.path.join(HERE_L, u["file"]))]
svg = open(SVG_PATH, encoding="utf-8").read() if os.path.exists(SVG_PATH) else ""
# real products (amazon.in) placed for each floor: kept apart from the layout data, keyed by layout file name
from furnish3d import furnish
models = {os.path.basename(LAYOUT): furnish(L), **{u["file"]: furnish(u["layout"], ground=False) for u in upper}}
for marker, value in (("/*__LAYOUT__*/null", L), ("/*__UPPER__*/[]", upper), ('/*__SVG__*/""', svg),
                      ("/*__MODELS__*/{}", models)):
    assert html.count(marker) == 1, marker
    html = html.replace(marker, js_literal(value))
html = html.replace("/*__LAYOUT_NAME__*/", os.path.basename(LAYOUT)).replace(
    "/*__PLAN_NAME__*/", os.path.basename(SVG_PATH))
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print("wrote", OUT, "with", len(upper), "floor(s) above")
