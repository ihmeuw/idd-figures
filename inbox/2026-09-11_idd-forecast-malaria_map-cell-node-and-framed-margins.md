---
from_repo: idd-forecast-malaria
date: 2026-09-11
slug: map-cell-node-and-framed-margins
category: feature-request
priority: medium
---

## Summary
Two layout pieces every multipanel map figure with per-panel legends needs are
built in the consumer today: `map_panel`'s title / map / legend / legend-title
stack as a placeable grid node, and a nested-grid margins helper. Both belong
in `layouts`.

## Context
idd-forecast-malaria restructured its figures onto Rule 7 (one module per
figure, each a `grids.grid` of cells). Its Figures 1, 2, 5, 6 and 16 appendix
stacks mix map panels (each with its own discrete bin legend) with framed
lines panels. `map_facet` covers rows of maps sharing bars but cannot hold a
non-map cell or a legend title under a discrete legend, so each map cell is a
nested node the consumer assembles from `map_cell_painter`, the private
`layouts.maps._legend_paint` adaptor and the private
`_assert_map_box_matches_extent` guard.

Consumer code to lift: `src/idd_forecast_malaria/lib/figures/maps.py`
(`map_node`, `node_letter_style`, `lock_map_aspect`) and
`src/idd_forecast_malaria/lib/figures/common.py` (`framed`).

## Details
1. **`map_node(...) -> Grid`** (or `map_panel(..., as_node=True)`): the same
   four-row stack `map_panel` builds, returned as a node for `grids.cell`, with
   the map cell named and its letter placed at the block corner. Needs a public
   `paint`-compatible adaptor for `bin_legend_panel` (today `_legend_paint`) and
   a public box guard (today `_assert_map_box_matches_extent`) so a figure can
   lock every map cell's aspect after `panel_grid`.
2. **`framed(content, *, margins) -> Grid`**: nested grids refuse `margins=`
   and the error says "add spacer rows/cols"; this is that 3 x 3 spacer grid
   with the `(left, bottom, right, top)` fractions as ratios. Every framed
   lines panel inside a full-bleed figure needs it.

## Suggested fix (optional)
Export both from `layouts.grids` / `layouts.maps`; `map_panel` itself becomes
`panel_grid(grid((1,1), [cell((0,0), map_node(...))], margins=...))`.
