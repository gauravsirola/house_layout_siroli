"""Build house3d.html (three.js 3D model) from layout.json and the plan SVG.
The JSON and SVG are embedded so the page also works when opened straight from disk;
when served over http (e.g. VS Code Live Server) the page loads the live layout.json instead.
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
svg = open(SVG_PATH, encoding="utf-8").read() if os.path.exists(SVG_PATH) else ""
for marker, value in (("/*__LAYOUT__*/null", load()), ('/*__SVG__*/""', svg)):
    assert html.count(marker) == 1, marker
    html = html.replace(marker, js_literal(value))
html = html.replace("/*__LAYOUT_NAME__*/", os.path.basename(LAYOUT)).replace(
    "/*__PLAN_NAME__*/", os.path.basename(SVG_PATH))
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print("wrote", OUT)
