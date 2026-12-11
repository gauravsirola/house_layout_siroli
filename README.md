# House layout – 2BHK + 1st floor with external dog-leg stair

To-scale floor plans, legends and a 3D model of a 2BHK house (34'-9" × 25'-10½") with an external stair block, and roof-slab sheds of 4'-0" on the SE and NE sides and 2'-0" on the NW and SW sides.

The 1st floor is an independent 2BHK stacked on the ground-floor walls:
- **Shed areas:** the sheds become its balconies (SE, NE) and a back terrace behind the bedrooms (NW, SW), all walled on the shed edge.
- **Entry:** from the stair's top landing, across the walkway and the SE balcony.
- **Stair to the roof:** it continues in a mumty (stair headroom room) on the roof.

The project has two versions of the house, each in its own folder:

| Folder | What it holds |
|---|---|
| [`regular/`](regular/) | The house as designed (25'-10½" deep), ground and 1st floor. This is the source data: [`regular/layout.json`](regular/layout.json) (ground floor) and [`regular/layout_floor1.json`](regular/layout_floor1.json) (1st floor). |
| [`extended/`](extended/) | The house 2'-0" deeper (27'-10½"), ground and 1st floor, derived from `regular/` by `scripts/make_extended.py`. See below for what differs. |
| [`scripts/`](scripts/) | The Python scripts that build everything |

Each folder has the same set of outputs:

| File in `regular/` | In `extended/` | What it is |
|---|---|---|
| `2bhk_plan_layout.svg` | `2bhk_extended.svg` | Ground-floor plan: walls (every piece named with its size), doors, windows, furniture, stair, sheds, compass and dimensions |
| `2bhk_plan_legend.svg` | `2bhk_extended_legend.svg` | Legend: room summary, staircase area, wall, room-wall, junction, shed and door/window tables |
| `2bhk_plan_layout_floor1.svg`, `2bhk_plan_legend_floor1.svg` | `2bhk_extended_floor1.svg`, `2bhk_extended_floor1_legend.svg` | The same for the 1st floor |
| `house3d.html` | `2bhk_extended_3d.html` | Interactive 3D model of both floors, from the ground to the roof |
| `layout.json`, `layout_floor1.json` | `layout_extended.json`, `layout_extended_floor1.json` | The data the files above are built from |

**The extended version** puts the extra 2'-0" into the kitchen and the dining + living room. It also has:
- a round ø5'-0" 6-seater table;
- the TV unit 1'-0" further from the main door;
- the attached bath's WC and basin swapped;
- a 7'-9" common bath, with the bedroom doors unchanged;
- on the ground floor, exhaust E1 10" × 10" at a 7'-4" sill (marked in 3D), and store door D6 moved to leave 4'-0" for the washing machine;
- in the kitchen, the 4-burner hob and 90 cm chimney centred on window W1, the chimney's duct straight out through a board in W1's upper part; wall cabinets over K1 and over K2 up to W1; the sink in K1's corner by P8 and the dishwasher right after it, under the counter top in a 1½" floor recess;
- a mandir in the hall, 6" off P6;
- a bar unit beside the fridge (bottles below, glass shelves and a glass cabinet above), and a study desk with an office chair in bedroom 2's south-east corner;
- the furniture on the plans drawn at the sizes of the products used in 3D, with the distances round it redone;
- in 3D only, the rooms styled: art, plants, rugs, curtains and roman blinds, a cane pendant over the table, a fluted walnut panel behind the TV, a lime-plaster backdrop and marigold garland behind the mandir, floating bedsides with lamps, mirrors over the basins, a tiled kitchen backsplash, and a coir mat and planters at the main door.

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
- **3D model:** open `regular/house3d.html` or `extended/2bhk_extended_3d.html` in a web browser. It needs an internet connection the first time it loads, to fetch the three.js 3D library.
  - Drag to orbit, right-drag to pan, scroll to zoom. It opens on the ground floor.
  - **Floor:** *Ground* or *1st floor* shows that floor with its walls cut 8'-6" above it (so the 8'-0" main door and the high exhausts show) and nothing above it. *Whole house* shows everything, with the roof. The **Cut walls at** slider sets the cut height by hand.
  - **Camera:** a 3D angle, or straight from the top, the south or the west.
  - **Look:** *Realistic* has a sky, plastered walls, tiled and wooden floors, window and door frames, a lawn and trees. *Plan drawing* has flat colours with outlines and the plan drawn on the ground floor.
  - **Show:** furniture, room labels (with height marks), wall names, and product links (tags over each product, plus a list at the bottom right).
  - **Furniture:** the beds, coffee table, study desk and office chair, dining table (a nesting set, its 6 chairs tucked under the top), TV unit, 65" TV (wall-mounted), fridge, washing machine, WCs, basins, and (extended) the hob, chimney, sink and mandir are real amazon.in products, at the sizes their listings give. The L sofa cum bed (4 + 2 seats) is drawn at standard sizes, as no listing gave its size. Wardrobes, kitchen base units, wall cabinets and the bar unit are made to measure, so they are drawn at the plan's size, not as products. The extended plans draw the furniture at these products' sizes; the regular plans still show the planned sizes. Bedroom TV units are simple shapes.
  - URL options work too, for example `house3d.html?view=west&cut=221&look=plan&off=tRooms`, or `&cam=215,300,64,372,190,34` for an eye-level view (camera x, y, height, then the point it looks at, in plan inches).

## Change the layout

Edit `regular/layout.json` (ground floor) or `regular/layout_floor1.json` (1st floor), then rebuild everything:

```
python scripts/build_all.py
python scripts/make_extended.py
python scripts/build_all.py --layout extended/layout_extended.json --name 2bhk_extended
```

The first command rebuilds `regular/`; the other two re-derive and rebuild `extended/`.

This needs Python 3. It uses only the standard library, so there is nothing to install.

If you open `house3d.html` through a local web server, it reads the layout files directly instead of its embedded copies. For example, run `python -m http.server` in the project folder, then open http://localhost:8000/regular/house3d.html in your browser. VS Code's Live Server extension works too.

### How the layout files are organised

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
| `build_all.py` | Rebuilds the plan and legend of every floor and the 3D model in one go, for `regular/layout.json` unless `--layout` names another file. The floors above come from the layout's `meta.upper_floors`. Outputs go next to the layout file; `--name` gives them a name of their own, and `--out-dir` and `--suffix` are there for other options. |
| `gen_plan.py`, `gen_legend.py`, `gen_3d.py` | Build one output each. `gen_3d.py` uses `house3d_template.html`. |
| `layoutlib.py` | Shared helpers: loading the layout, feet-inch labels, wall lengths |
| `migrate_to_layout_json.py` | One-time script that created `regular/layout.json`. It will not overwrite the file. |
| `make_extended.py` | Derives both extended floors (`extended/layout_extended.json`, `extended/layout_extended_floor1.json`) from `regular/`. Re-run it after changing the regular layouts, then build `extended/` as shown above. |
| `amazon_catalog.json`, `furnish3d.py` | The amazon.in products used in 3D (name, link, listed size) and the script that places each one where its piece is on the plan, back to the same wall, at its real size. It also draws the made-to-measure pieces and, for the extended option, the styling. `python scripts/furnish3d.py extended/layout_extended.json` lists what goes where. |
| `check_dims.py` | Checks that a layout's numbers add up: every dimension label against its drawn length, outside chains plus walls against the overalls, room and furniture labels. For example, `python scripts/check_dims.py extended/layout_extended_floor1.json`. |
| `make_floor1.py` | One-time script that created `regular/layout_floor1.json` from the ground floor. It overwrites only with `--force`, which would discard edits made to the file. |

The reference photos of the original drawing are kept out of the repo.
