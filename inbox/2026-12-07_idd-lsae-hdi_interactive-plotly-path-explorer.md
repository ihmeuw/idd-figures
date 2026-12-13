---
from_repo: idd-lsae-hdi
date: 2026-12-07
slug: interactive-plotly-path-explorer
category: feature-request
priority: medium
---

## Summary

idd-lsae-hdi has one interactive figure, a plotly page of one path per unit with the
hovered path highlighted, and asks for a plotly painter for it in idd-figures, which draws
with matplotlib only.

## Context

idd-lsae-hdi draws its figures with idd-figures' painters (installed at 50470f9). This is
the one figure of the repo that is not a matplotlib figure, so none of your painters can
draw it: the only mention of plotly in the package is a comment in `lib/palettes.py` (the
palette is hex strings because strings survive plotly and HTML payloads). Its marks are
therefore drawn in idd-lsae-hdi. It is sent apart from
`2026-12-07_idd-lsae-hdi_painters-and-painter-options.md`, which lists the matplotlib
painters and options, because it is a different backend.

The figure is the interactive form of what your `trajectory_panel` draws: one path per
group through points ordered by a column.

## Details

Paths are relative to the idd-lsae-hdi repo root; the files are in that repo's working tree
and are not committed yet.

- `src/idd_lsae_hdi/lib/figures/aid_explorer.py`
- `tests/lib/figures/test_aid_explorer.py`

What the page shows and what the functions take:

| Piece | What it does |
|---|---|
| `plot_aid_explorer(frame, *, x, y, unit_col, label_col, year_col, hover, x_name, y_name, xlabel, ylabel, color, highlight, size, title)` | Returns a plotly Figure. `frame` is long: one row per unit and year. One faint path per unit (line and markers), through the unit's years in order. One more trace, empty until hover, is the highlight. |
| the tooltip (`hover_template`) | The unit's name, the year, x and y, and one entry per column of `hover` (a mapping from column to the name its value is printed under). Every field has an explicit number format. |
| the hover script (`POST_SCRIPT`) | On hover, the highlight trace is filled with the hovered unit's own points, so its whole path is drawn thick in the highlight color; on leaving, it is emptied. |
| `write_aid_explorer(fig, path, *, embed_js=True)` | Writes the page as one HTML document with the hover script. `embed_js=False` puts one `plotly.min.js` beside the page instead of inside it. |

Three things the working version does for a reason, each recorded in its module docstring:

- One highlight trace is restyled on hover, not every trace. Restyling about 200 traces on
  each mouse move made the page unusable.
- The traces are SVG (`go.Scatter`), not WebGL (`scattergl`), which shows nothing where
  WebGL is unavailable (remote desktops).
- The payload is kept small: coordinates are rounded, the unit's name is stored once as the
  trace name, and x and y are not repeated in `customdata`. With plotly.js embedded
  (about 4.9 MB) that library sets the floor on the file's size.

plotly is imported inside the functions, so importing the module does not need it; in
idd-lsae-hdi it comes with an optional dependency group.

## Suggested fix (optional)

A plotly painter in idd-figures with the same split as above: a function that returns the
plotly Figure from a long frame, and a writer for the HTML page. The defaults of ours that
name this project's quantities (the axis labels, the tooltip names and the hover columns)
would be arguments there.
