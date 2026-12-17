# helpers

The math a painter needs before it can draw. A helper returns values and draws nothing.

## The contract

- A helper is not run by a painter: a painter does no math (`../painters/CLAUDE.md`).
- Each helper's docstring states the same four things: what it does, what it takes, what
  it returns, and where it is recommended.
- The recommendation is the first of caller and layout that has what the helper takes. A
  helper that takes rows is recommended in the caller. One that takes the Axes is
  recommended in the layout's cell, through `layouts.grids.on_axes`. Nothing fails when a
  helper is run by the other of the two.

## What is here

One module per kind of figure, named for it (bars, areas, histogram, hexbin, heatmap,
pies, composition, scatter, beeswarm, strip, maps, legend), plus `order.py` (rows put in
the order a line or a path is drawn in) and `ticks.py` (the values a cell is given to name
the positions on an axis).

`beeswarm.py` is the one whose positions need the Axes: the placement works in pixels, so
the limits, the box of the Axes and the size of the Figure are final before it runs.

The helpers of the map painters predate this folder and sit beside it: `../bins.py`,
`../colors.py` and `../layouts/geometry.py`.

## More

`ROLES.md` at the root of the source repo (not installed), section "Helpers".
