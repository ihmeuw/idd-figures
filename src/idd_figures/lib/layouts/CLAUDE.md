# layouts

A layout makes the Figure and every Axes. It has two levels. The grid sizes the figure,
places each Axes and splits rows into panels. The cell sets up one Axes and runs its
painters.

## The contract

- **Every position is explicit.** A figure is a tree of GridSpecs. Nothing here calls
  `tight_layout` or `constrained_layout`, and saving uses the figure's declared size
  (`../io.py`).
- **Sizes are derived, not picked by eye.** `geometry.py` holds the solvers: pure
  functions with no matplotlib import, which account for how matplotlib charges gaps
  against the mean cell and for a fixed-aspect panel's height following from its width.
- **The cell works in a fixed order:** the scale, what the content asks for, the values
  the caller passed (limits, ticks, labels, grid), then each painter in turn. A painter's
  data is computed on the Axes first when it is given as `on_axes(helper, ...)`; a named
  cell keeps what its helpers returned in `fig.rows_by_name`. The cell's title and its
  letter (`letter=`, on any cell with an Axes) are put on last. The caller chooses the
  values and names the painters; it does not hold the Axes.
- **A map's aspect is set explicitly,** and a guard raises when the margins or the row
  spacing would break the derived box.

## What is here

- `grids.py`: the tree and its realisation. The small constructors (`grid`, `cell`,
  `paint`, `on_axes`, `axes_call`, `label`, `legend`, `colorbar`, `blank`, `inset`) build
  a tree; `panel_grid` realises it; `facet_grid` and `pair_grid` generate common trees. A
  cell holds a painter call, a list of them, a nested grid, or a reserved slot for a
  label, legend or colour bar.
- `geometry.py`: the solvers named above.
- `maps.py`: map layouts (`map_cell`, `map_panel`, `map_facet`). Importing it imports the
  geo stack; the rest of the library does not. A map panel takes further painter calls
  (`paints=`), and each of its layers is drawn at the `zorder` its style dict gives.
- `composition.py`: the ternary layout (mpltern).
- `anatomy.py`: an overlay that boxes a figure's panels, labels, title, ticks and margins,
  for checking a layout.

## More

`ROLES.md` at the root of the source repo (not installed), section "The layout". The
figures in `../guides.py` annotate the layout's knobs on real layouts.
