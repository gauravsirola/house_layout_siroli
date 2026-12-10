"""Rebuild every output from a layout file: plan SVG and legend SVG for each floor, then one 3D HTML.
The floors above come from the layout's meta.upper_floors (e.g. layout_floor1.json -> *_floor1.svg),
found next to the layout file.
Usage:
  python scripts/build_all.py                       # regular/layout.json -> regular/2bhk_plan_layout.svg, ...
  python scripts/build_all.py --layout extended/layout_extended.json --name 2bhk_extended
      # -> extended/2bhk_extended.svg, extended/2bhk_extended_legend.svg, extended/2bhk_extended_3d.html
Outputs go next to their layout file, unless --out-dir names another project subfolder.
"""
import argparse, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ap = argparse.ArgumentParser()
ap.add_argument("--layout", default="regular/layout.json", help="layout file, relative to the project folder")
ap.add_argument("--suffix", default="", help="added to every output file name")
ap.add_argument("--out-dir", default=None, help="project subfolder for the outputs (default: the layout's folder)")
ap.add_argument("--name", default="", help="base name: NAME.svg, NAME_legend.svg, NAME_3d.html")
a = ap.parse_args()
if a.out_dir is None:
    a.out_dir = os.path.dirname(a.layout)


def out(fn):
    return os.path.join(a.out_dir, fn).replace("\\", "/") if a.out_dir else fn


def names(sfx):
    if a.name:
        return f"{a.name}{sfx}.svg", f"{a.name}{sfx}_legend.svg"
    return f"2bhk_plan_layout{sfx}.svg", f"2bhk_plan_legend{sfx}.svg"


three = f"{a.name}{a.suffix}_3d.html" if a.name else f"house3d{a.suffix}.html"


def run(script, target, layout, plan):
    env = dict(os.environ, LAYOUT_JSON=layout, PLAN_SVG=plan, HTML_3D=three)
    subprocess.run([sys.executable, os.path.join(HERE, script), os.path.join(ROOT, target)], check=True, env=env)


with open(os.path.join(ROOT, a.layout), encoding="utf-8") as f:
    upper = json.load(f)["meta"].get("upper_floors", [])
here = os.path.dirname(a.layout)
floors = [(a.layout, a.suffix)] + [(os.path.join(here, u["file"]).replace("\\", "/"), a.suffix + u["suffix"]) for u in upper]
for layout, sfx in floors:
    plan, legend = names(sfx)
    run("gen_plan.py", out(plan), layout, out(plan))
    run("gen_legend.py", out(legend), layout, out(plan))
run("gen_3d.py", out(three), a.layout, out(names(a.suffix)[0]))
