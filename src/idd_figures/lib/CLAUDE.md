# lib: the figure library

A figure made with this library is the work of a caller, a layout and painters; helpers
are the math. The statement of who does what is `ROLES.md` at the root of the source repo
(not installed). It also lists every painter and helper with what a caller needs to know.

## The groups

- `painters/`: each is handed an Axes and rows of data, adds marks and returns the Axes.
  Guide: `painters/CLAUDE.md`.
- `layouts/`: make the Figure and every Axes. Guide: `layouts/CLAUDE.md`.
- `helpers/`: the math a painter needs before it can draw. Guide: `helpers/CLAUDE.md`.
- `interactive/`: plotly figures. Each builds a plotly Figure and returns it, with no IO.
  It needs the `interactive` extra. No guide of its own.

## The modules at this level

Shared by the groups and by callers.

- Numbers on an axis or in a label: `numbers.py`.
- Colour: `colors.py` (bin colours, diverging and binned colormaps), `palettes.py`
  (shared palettes), `bins.py` (binning for maps and any binned figure).
- Style: `style.py` (marker sizing, distinct colours, legend and axis utilities, used by
  callers and layouts) and `styles.py` (the cascading style dicts of the map stack).
- Tidy frames: `frames.py`.
- Saving: `io.py`. The caller saves; painters and layouts do not. It does not use
  `bbox_inches="tight"`, which would undo the explicit placement.
- Made-up data and worked examples: `example_data.py`, `geo_fixture.py`, `examples.py`,
  and `guides.py` (figures that annotate the layout's own knobs).

The helpers of the map painters predate `helpers/` and sit elsewhere: `bins.py`,
`colors.py` and `layouts/geometry.py`.

## Imports

Import submodules explicitly (`from idd_figures.lib.painters.lines import lines_panel`).
The package does not import its submodules, so importing one module never pulls in an
optional dependency. A module that needs the geo stack (cartopy, shapely) or mpltern says
so in its docstring: `painters/maps.py`, `layouts/maps.py`, `helpers/maps.py`,
`painters/composition.py` and `layouts/composition.py`.

## When a call stops working after a lock moves

`CHANGES.md` at the root of the source repo (not installed) lists, newest first, the
commits that make an existing call fail or draw something else, with what the caller
writes instead.
