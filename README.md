# House layout – 2BHK + 1st floor with external dog-leg stair

To-scale floor plans, legends and a 3D model of a 2BHK house (34'-9" × 25'-10½") with an external stair block, and roof-slab sheds of 4'-0" on the SE and NE sides and 2'-0" on the NW and SW sides.

The 1st floor is an independent 2BHK stacked on the ground-floor walls:
- **Shed areas:** the sheds become its balconies (SE, NE) and a back terrace behind the bedrooms (NW, SW), all walled on the shed edge.
- **Entry:** from the stair's top landing, across the walkway and the SE balcony.
- **Stair to the roof:** it continues in a mumty (stair headroom room) on the roof.

Each floor has one data file: [`layout.json`](layout.json) for the ground floor and [`layout_floor1.json`](layout_floor1.json) for the 1st floor.

| File | What it is |
|---|---|
| [`2bhk_plan_layout.svg`](2bhk_plan_layout.svg) | Floor plan: walls, doors, windows, furniture, stair, sheds, compass and dimensions |
| [`2bhk_plan_legend.svg`](2bhk_plan_legend.svg) | Legend: room summary, wall, room-wall, junction, shed and door/window tables |
| [`2bhk_plan_layout_floor1.svg`](2bhk_plan_layout_floor1.svg), [`2bhk_plan_legend_floor1.svg`](2bhk_plan_legend_floor1.svg) | The same for the 1st floor |
| [`house3d.html`](house3d.html) | Interactive 3D model of both floors, built on top of the ground plan, from ground to the roof |
| [`layout.json`](layout.json), [`layout_floor1.json`](layout_floor1.json) | The source data for the ground and 1st floors |
| [`extended/`](extended/) | Option: the house 2'-0" deeper (27'-10½"), with the extra depth in the kitchen and the dining + living room. Compared with the main layout it also has: a round ø5'-0" 6-seater table, the TV unit 1'-0" further from the main door, exhaust E1 10" × 10" at a 7'-4" sill (marked in 3D), and store door D6 moved to leave 4'-0" for the washing machine. It holds its own plan (`2bhk_extended.svg`), legend, 3D model and data. |
| [`scripts/`](scripts/) | The Python scripts that build the outputs |

## Get a copy of the repo

You need [Git](https://git-scm.com/downloads) installed. In a terminal, run:

```
git clone https://github.com/gauravsirola/house_layout_siroli.git
cd house_layout_siroli
```

This creates a `house_layout_siroli` folder with the full project and its history. To fetch later changes, run `git pull` inside that folder.

If you only want the files without Git, use **Code → Download ZIP** on the GitHub page.

## View the drawings

- **Plan and legend:** open the `.svg` files in any web browser. They are vector files, so you can zoom in as far as you like.
- **3D model:** open `house3d.html` in a web browser. It needs an internet connection the first time it loads, to fetch the three.js 3D library.
  - Drag to orbit, right-drag to pan, scroll to zoom.
  - The panel on the left turns on and off the 1st floor, the plan drawing on the ground floor, furniture, staircase, roof, room names and wall names.
  - The cut-height slider cuts the model down so you can look inside. **Ground** and **1st floor** jump to a cut 7'-0" above that floor; **Whole** shows everything.
  - URL options work too, for example `house3d.html?view=west&cut=221&off=tRooms,tWalls`.

## Change the layout

Edit `layout.json` (ground floor) or `layout_floor1.json` (1st floor), then rebuild everything:

```
python scripts/build_all.py
```

This needs Python 3. It uses only the standard library, so there is nothing to install.

If you open `house3d.html` through a local web server, it reads the layout files directly instead of its embedded copies. For example, run `python -m http.server` in the project folder, then open http://localhost:8000/house3d.html in your browser. VS Code's Live Server extension works too.

### How `layout.json` is organised

- **Units and axes:**
  - All lengths are in inches.
  - The origin is the outer north-west corner of the house.
  - In the plan, x grows east and y grows south. Heights (z) grow up.
  - North, east, south and west are *plan* directions (plan north is up). The house is turned 45°: true north is 45° clockwise of plan north, so Wall A (main entry) faces SE, Wall B NE, Wall C NW and Wall D SW (`meta.orientation`).
- **Floors:** `layout_floor1.json` has the same sections as `layout.json`. Its heights are measured from the 1st-floor level (+11'-5"), and its wall and junction names start with `1`. Parts of the ground floor that change once the 1st floor is built carry flags:
  - `only_if_top`: the terrace parapets, which are left out.
  - `only_if_upper`: parts that appear only then.
  - `clip_under_upper`: railings that stop under the new beams.
- **Main sections:**

  | Section | Holds |
  |---|---|
  | `walls` | Structural walls: outer Walls A–D (9"), partitions P1–P8 (4½") and stair-block walls S1–S5 (4½"), with heights |
  | `openings` | Doors, windows and exhausts, with sizes and sill heights |
  | `room_walls` | One name per wall, for example `MB-N` (master bedroom, north), each with its own thickness × length |
  | `junctions` | Corner and junction blocks J1–J22 |
  | `terrace` | Roof slab, parapets and the sheds `SH-SE`, `SH-NE`, `SH-NW`, `SH-SW` (roof slab carried out past the walls). On the 1st floor it also holds the mumty. |
  | `rooms`, `furniture`, `stair`, `railings`, `columns` | The rest of the model |
  | `annotations` | Plan-only dimensions and notes |
  | `legend` | The legend's text |

### Scripts

| Script | Purpose |
|---|---|
| `build_all.py` | Rebuilds the plan and legend of every floor and the 3D model in one go. The floors above come from `meta.upper_floors` in `layout.json`. `--layout` and `--suffix` build an alternative layout file into separately named outputs; `--out-dir` and `--name` put them in a folder under a name of their own. |
| `gen_plan.py`, `gen_legend.py`, `gen_3d.py` | Build one output each. `gen_3d.py` uses `house3d_template.html`. |
| `layoutlib.py` | Shared helpers: loading the layout, feet-inch labels, wall lengths |
| `migrate_to_layout_json.py` | One-time script that created `layout.json`. It will not overwrite the file. |
| `make_extended.py` | Derives `extended/layout_extended.json` from `layout.json` (the 2'-0" deeper option). Re-run it after changing `layout.json`, then build with `python scripts/build_all.py --layout extended/layout_extended.json --out-dir extended --name 2bhk_extended`. |
| `check_dims.py` | Checks that a layout's numbers add up: every dimension label against its drawn length, outside chains plus walls against the overalls, room and furniture labels. For example, `python scripts/check_dims.py extended/layout_extended.json`. |
| `make_floor1.py` | One-time script that created `layout_floor1.json` from the ground floor. It overwrites only with `--force`, which would discard edits made to the file. |

The reference photos of the original drawing are kept out of the repo.
