# House layout – 2BHK with external dog-leg stair

A to-scale floor plan, legend and 3D model of a 2BHK house (34'-9" × 25'-10½") with an external stair block that leads up to the terrace, and roof-slab sheds of 4'-0" on the SE and NE sides and 2'-0" on the NW and SW sides.

All three outputs are generated from one data file, [`layout.json`](layout.json).

| File | What it is |
|---|---|
| [`2bhk_plan_layout.svg`](2bhk_plan_layout.svg) | Floor plan: walls, doors, windows, furniture, stair, sheds, compass and dimensions |
| [`2bhk_plan_legend.svg`](2bhk_plan_legend.svg) | Legend: room summary, wall, room-wall, junction, shed and door/window tables |
| [`house3d.html`](house3d.html) | Interactive 3D model, built on top of the plan, from ground to terrace |
| [`layout.json`](layout.json) | The source data the three files above are built from |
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
  - The panel on the left turns on and off the plan drawing on the floor, furniture, staircase, terrace, room names and wall names.
  - The wall-height slider cuts the walls down so you can look inside.

## Change the layout

Edit `layout.json`, then rebuild all three outputs:

```
python scripts/build_all.py
```

This needs Python 3. It uses only the standard library, so there is nothing to install.

If you open `house3d.html` through a local web server, it reads `layout.json` directly instead of its embedded copy. For example, run `python -m http.server` in the project folder, then open http://localhost:8000/house3d.html in your browser. VS Code's Live Server extension works too.

### How `layout.json` is organised

- **Units and axes:**
  - All lengths are in inches.
  - The origin is the outer north-west corner of the house.
  - In the plan, x grows east and y grows south. Heights (z) grow up.
  - North, east, south and west are *plan* directions (plan north is up). The house is turned 45°: true north is 45° clockwise of plan north, so Wall A (main entry) faces SE, Wall B NE, Wall C NW and Wall D SW (`meta.orientation`).
- **Main sections:**

  | Section | Holds |
  |---|---|
  | `walls` | Structural walls: outer Walls A–D (9"), partitions P1–P8 (4½") and stair-block walls S1–S5 (4½"), with heights |
  | `openings` | Doors, windows and exhausts, with sizes and sill heights |
  | `room_walls` | One name per wall, for example `MB-N` (master bedroom, north), each with its own thickness × length |
  | `junctions` | Corner and junction blocks J1–J22 |
  | `terrace` | Roof slab, parapets and the sheds `SH-SE`, `SH-NE`, `SH-NW`, `SH-SW` (roof slab carried out past the walls) |
  | `rooms`, `furniture`, `stair`, `railings`, `columns` | The rest of the model |
  | `annotations` | Plan-only dimensions and notes |
  | `legend` | The legend's text |

### Scripts

| Script | Purpose |
|---|---|
| `build_all.py` | Rebuilds the plan, legend and 3D model in one go. `--layout` and `--suffix` build an alternative layout file into separately named outputs. |
| `gen_plan.py`, `gen_legend.py`, `gen_3d.py` | Build one output each. `gen_3d.py` uses `house3d_template.html`. |
| `layoutlib.py` | Shared helpers: loading the layout, feet-inch labels, wall lengths |
| `migrate_to_layout_json.py` | One-time script that created `layout.json`. It will not overwrite the file. |

The reference photos of the original drawing are kept out of the repo.
