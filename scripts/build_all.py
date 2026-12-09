"""Rebuild every output from a layout file: plan SVG, legend SVG, then the 3D HTML (which embeds the plan).
Usage:
  python scripts/build_all.py                                   # layout.json -> 2bhk_plan_layout.svg, ...
  python scripts/build_all.py --layout layout_option_kitchen.json --suffix _option_kitchen
"""
import argparse, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ap = argparse.ArgumentParser()
ap.add_argument("--layout", default="layout.json", help="layout file in the project folder")
ap.add_argument("--suffix", default="", help="added to every output file name")
a = ap.parse_args()

plan = f"2bhk_plan_layout{a.suffix}.svg"
env = dict(os.environ, LAYOUT_JSON=a.layout, PLAN_SVG=plan)
for script, out in (("gen_plan.py", plan), ("gen_legend.py", f"2bhk_plan_legend{a.suffix}.svg"),
                    ("gen_3d.py", f"house3d{a.suffix}.html")):
    subprocess.run([sys.executable, os.path.join(HERE, script), os.path.join(ROOT, out)], check=True, env=env)
