"""Rebuild every output from a layout file: plan SVG and legend SVG for each floor, then one 3D HTML.
The floors above come from the layout's meta.upper_floors (e.g. layout_floor1.json -> *_floor1.svg).
Usage:
  python scripts/build_all.py                                   # layout.json -> 2bhk_plan_layout.svg, ...
  python scripts/build_all.py --layout layout_option_kitchen.json --suffix _option_kitchen
"""
import argparse, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ap = argparse.ArgumentParser()
ap.add_argument("--layout", default="layout.json", help="layout file in the project folder")
ap.add_argument("--suffix", default="", help="added to every output file name")
a = ap.parse_args()


def run(script, out, layout, plan):
    env = dict(os.environ, LAYOUT_JSON=layout, PLAN_SVG=plan)
    subprocess.run([sys.executable, os.path.join(HERE, script), os.path.join(ROOT, out)], check=True, env=env)


with open(os.path.join(ROOT, a.layout), encoding="utf-8") as f:
    upper = json.load(f)["meta"].get("upper_floors", [])
floors = [(a.layout, a.suffix)] + [(u["file"], a.suffix + u["suffix"]) for u in upper]
for layout, sfx in floors:
    plan = f"2bhk_plan_layout{sfx}.svg"
    run("gen_plan.py", plan, layout, plan)
    run("gen_legend.py", f"2bhk_plan_legend{sfx}.svg", layout, plan)
run("gen_3d.py", f"house3d{a.suffix}.html", a.layout, f"2bhk_plan_layout{a.suffix}.svg")
