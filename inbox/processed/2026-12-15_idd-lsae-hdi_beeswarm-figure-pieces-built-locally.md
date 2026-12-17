---
from_repo: idd-lsae-hdi
date: 2026-12-15
slug: beeswarm-figure-pieces-built-locally
category: feature-request
priority: high
---

## Summary

Four figures that had been built by hand in a notebook (a beeswarm over shaded bands, range
bars with unit dots, and two map figures) were rebuilt in idd-lsae-hdi's `lib/figures` as
compositions of your painters, helpers and layouts. Doing so took fifteen general pieces
that are not in idd-figures. This note lists them, with the working version of each, so
that you can take them over. For two of them (13 and 14, on maps) we found no way inside
your layout and do them on the finished figure. It also reports two findings about the beeswarm placing, and asks one question
from Bobby about how the paper's figures should be built (last section of Details).

## Context

Figure 1, the beeswarm: one dot per row (204 rows), placed by `beeswarm_positions` along a
horizontal value axis, colored by a group column, every dot outlined; five shaded bands of
the value axis under the dots, each with a text at its bottom center; a dashed grid at
every 0.1 with lighter lines halfway; the legend in a row of its own under the panel.

Figure 2, the range bars: one bar per country for one year (a thin line from the lowest to
the highest unit value, a tick at the mean, a diamond at the country's own value), the
country's units as jittered dots over the line, the same shaded bands and dashed lines at
their cut-offs along the value axis, country names upright under the panel, and the legend
in a row under the names. There are four such figures, 40 to 88 countries each, and the
panel's width follows the number of countries.

Figures 3 and 4, the maps: admin 2 units (47,854 polygons) filled in binned classes, the
country outlines over them, the admin 1 outlines between the fill and the country outlines,
no anti-aliasing on the fill, and a class legend whose first swatch is the gray of the units
without a value. Figure 3 is one map over its legend, with a text per class. Figure 4 is the
HDI map full width, the legend under it, and the three index maps in a row under the
legend, with the lowest class written as "< 0.5".

Bobby plans to put panels of these kinds in multi-panel figures for the paper.

What they are drawn with, all of it yours: `beeswarm_limits`, `beeswarm_positions`,
`BEESWARM_DOTS`, `range_bar_positions`, `range_dot_positions`, `range_bars_panel`,
`scatter_panel`, `shaded_region`, `reference_lines`, `point_labels`, `category_ticks`,
`legend_handles`, and the layouts `grid`, `cell`, `paint`, `axes_call`, `legend`,
`banded_grid`, `inch_grid`; for the maps `map_facet` as it is (its rows, a `cbar` per row,
the title band, the panel titles, and a row's own `boundary_style`, which gives figure 4
thinner country outlines on its three small maps), `binned_colormap`, `map_bin_labels` (its
`le=` writes the "< 0.5") and `disputed_boundary_painter`. No painter was written here.

Version: everything below was read from idd-figures as installed here, d8e5de6 (the pin in
our `uv.lock`). Your `main` was at 2536560 on 2026-12-15 09:14; nothing after d8e5de6 was
read, so an item may already be done there.

Where ours is. Paths are relative to the idd-lsae-hdi repo root; the changes are in that
repo's working tree and are not committed.

- `src/idd_lsae_hdi/lib/figures/layout.py`: `legend_under`, `legend_overhang`, `one_panel`
  (`legend_at`, `legend_h`, `cell_values`), `stepped_ticks`, `stepped_grid`
- `src/idd_lsae_hdi/lib/figures/helpers.py`: `shaded_bands`, `group_entries`
- `src/idd_lsae_hdi/lib/figures/levels.py`: `beeswarm_panel` (`label_col=None`, `edge_color`,
  `edge_width`, `group_order`, `bands`), `beeswarm_moves`
- `src/idd_lsae_hdi/lib/figures/dispersion.py`: `inequality_panel`, `names_room`,
  `plot_inequality` (now two cells that paint `inequality_panel`)
- `src/idd_lsae_hdi/lib/figures/maps.py`: `finish_map_cells`, `map_scale` (`class_labels`,
  `open_low`, `missing_label`), `plot_choropleth` (the same three, `admin1`, `admin1_style`,
  `antialiased`)
- `src/idd_lsae_hdi/lib/figures/spec_maps.py`: `figure_maps_indices` (the same six,
  `bar_under` and `index_boundary_style`)
- tests: `tests/lib/figures/test_layout.py`, `test_helpers.py`, `test_levels.py`,
  `test_dispersion.py`, `test_maps.py`, `test_spec_maps.py`

How it was checked, on the paper's data:

- Figure 1 was first written as one cell directly in your vocabulary (`grid`, `cell`, a list
  of `paint` calls with `on_axes(beeswarm_positions, ...)`, `axes_call` items, a `legend`
  cell). The same figure through the functions above renders the same pixels (0 of
  1,008,000 differ: 12 by 8.4 inches at 100 dpi).
- Figure 2 had been made by calling our two-panel range-bar figure and then changing the
  finished Figure (removing a panel, resizing and moving dots, rebuilding the legend). Its
  four figures through `inequality_panel` have the same dots, diamonds, ranges, bands,
  lines, limits and names (4,198 to 20,590 dots a figure).
- Figures 3 and 4 had been made by building the `map_facet` rows in the notebook and then
  walking the finished Figure's Axes (anti-aliasing off on every `PatchCollection` of a
  `GeoAxes`, then `admin1.boundary.plot(..., zorder=2.5)`). Each is now one call of our
  figure function and renders the same pixels (0 of 1,334,400 and 0 of 1,752,000 differ, at
  100 dpi). One map takes 10 s to draw, the four of figure 4 take 64 s.
- Figures 1 and 2 in one figure: an `inch_grid` of five cells (the beeswarm across the top, two
  range-bar panels sharing a y-axis under it, a title and one legend row) built without any
  further piece.

## Details

### The pieces, each once

| # | Piece | Yours at d8e5de6 | Ours | What we ask |
|---|---|---|---|---|
| 1 | A legend row under the body | `banded_grid` puts its legend row under the title, above the body; `facet_grid` takes its bands from it | `layout.legend_under` stacks three rows inside the body (the body, a row for the tick labels and axis label, the legend row); `layout.one_panel(legend_at="below")` and `dispersion.plot_inequality` use it | The legend row's place as an option of `banded_grid`, and through it of `facet_grid` |
| 2 | Legend entries read from the panels | A `legend(...)` cell draws the `(handles, labels)` pair it was given. Legend cells are drawn after every painter, but nothing reads the panels' labeled marks at that point | `layout.one_panel(legend="panels")` builds the figure twice: once without the row to read `ordered_legend` of the panels, then again with the entries. For the beeswarm that doubles the placing, so the entries are made beforehand by `helpers.group_entries` and the dots' outline is repeated there by hand | A legend cell that takes its entries from the labeled marks of named cells when it is drawn |
| 3 | Bands between cut-offs, with a text in each | `shaded_region` is one rectangle per call; its text is at the center of a closed rectangle or 4 points inside a corner | `helpers.shaded_bands(ax, cuts, colors=, axis=, alpha=, labels=, label_at=, label_style=)`: one `shaded_region` call per band, the outer bands open-sided, and one `point_labels` call for the texts with `xycoords=("data", "axes fraction")`. Both figure types take it as `bands=` | Either a bands helper, or text anchors on `shaded_region` at the middle of a side ("lower center", "upper center", "center left", "center right") |
| 4 | Ticks and a grid at a regular step | `helpers/ticks.py` has `category_ticks` only. A cell's `grid` is one `Axes.grid` call | `layout.stepped_ticks(lim, step, offset=)` and `layout.stepped_grid(axis, lim, step, minor_step=, style=, minor_style=, labelsize=)`, which returns `{"xticks": ..., "grid": {...}, "axes": [axes_call(...), ...]}` for a cell | The two as helpers ("Recommended in: the caller"), or cell values for minor ticks and for a grid below the marks |
| 5 | An outline on a beeswarm's dots | `BEESWARM_DOTS` fixes `edgecolors=None` and `linewidths=SCATTER_LW`; the packing counts that stroke (`visual_diameter_px`: `sqrt(s) + SCATTER_LW`) | `beeswarm_panel(edge_color=, edge_width=)` replaces the two keys of a copy of `BEESWARM_DOTS` | The stroke's width as an argument of the placing, with the dots' arguments derived from it |
| 6 | The rows an `on_axes` helper computed | The cell hands them to the painter and keeps nothing (`_paint_cell`) | `levels.beeswarm_moves(ax, frame, ...)` runs `beeswarm_positions` a second time on the finished Axes and returns each dot's position on the value axis and its distance from the row's value | A way to get the rows back from the Figure; and the value-axis move as a column of what `beeswarm_positions` returns |
| 7 | One swarm without a category | `beeswarm_limits` and `beeswarm_positions` require a `category` column | `beeswarm_panel(label_col=None)` adds a column with one value and sets no ticks on that axis | `category=None` for one swarm |
| 8 | Legend entries for the groups present | `legend_handles(colors, kind=, styles=)` makes an entry per color it is given | `helpers.group_entries(groups, colors, kind=, style=, wrap=)` keeps the colors whose group is present, in the palette's order, applies one style to every handle and can break a label over lines. Small; it can stay ours | Nothing, unless you want it |
| 9 | Range bars for one year | `range_bar_positions`, `range_dot_positions` and `range_bars_panel` take `years=(first, second)`: two bars per group to either side of its position, the first gray and the second colored | `inequality_panel(years=2023)` gives them the pair `(None, 2023)`, whose first no row has, with `pair_offset=0.0`: only the colored bar is drawn, on the group's tick | One bar per group as a form of its own |
| 10 | The unit dots of a range bar: their color and what they sit over | `range_bars_panel` draws them at z-order 1 (the bar is at 2, the mean's tick at 3, the diamond at 4) in the bar's color. `dot_s` and `dot_alpha` are arguments, and `range_dot_positions` has `spread` | `inequality_panel(dots="over", dot_color=)`: the dots are not given to `range_bars_panel`; a second call, of `scatter_panel`, paints the same `range_dot_positions` rows at z-order 3.5, once per color, and the bar's color of each dot is looked up here | `dot_color` and the dots' place (under or over the bar) as arguments of `range_bars_panel` |
| 11 | What the diamond marks | `range_bars_panel` reads the column `med` and draws a diamond there for every bar | `inequality_panel(marker_col=)` copies another column of the statistics into `med` before the bars are placed (the group's own value in place of the median of its units), or missing values for no diamond | The diamond's column as an argument, with None for no diamond |
| 12 | A legend row wider than its figure | A legend cell draws `Axes.legend(..., loc="center")` in its Axes (`_draw_deferred`). The legend is as wide as its entries need, whatever the cell's width, and what runs past the figure's edge is not drawn. Nothing reports it | `layout.legend_overhang(fig)` lays the legend out and returns the inches past the edge; `one_panel`, `facets` and `titled` warn when it is more than 0. `group_entries(wrap=)` breaks a label over lines | A message when a legend is wider than the figure; and, if you want it, as many columns as fit when `ncol` is not given |

| 13 | A layer's outlines between the fill and the boundary | A map cell's `admin1_gdf` is drawn by `basemap_painter` at z-order 1, under the fill (2): a fill that covers the land hides it. `choropleth_painter` has `zorder` and `boundary_zorder`, which `map_cell_painter` does not pass on. `map_facet` gives a panel one painter and no place for a second | `maps.finish_map_cells(fig, admin1=, admin1_style=)` runs after `map_facet` has returned: on every Axes named `map:...` in `fig.axes_by_name` it calls your `disputed_boundary_painter` with `zorder=2.5` and `linestyle="-"`, the one painter of yours that draws a layer's outlines at a z-order it is given. A workaround | A z-order for the admin 1 layer, or outline layers of a map cell above the fill, each with its `gdf`, style and z-order |
| 14 | No anti-aliasing on the fill | `poly_style` has `edgecolor` and `linewidth`. `choropleth_painter` passes no `antialiased` to `GeoDataFrame.plot`, for the fill or for the missing fill. With `linewidth=0` a raster output shows pale seams between neighboring polygons | `finish_map_cells(antialiased=False)` sets it off on the `PatchCollection`s of the map Axes after the layout, which reaches into what your painter drew. A workaround | `antialiased` as a key of `poly_style`, applied to the missing fill too |
| 15 | A swatch for the units without a value | The missing fill (`missing_color`, `missing_style`) is not in the legend. A panel's `colors` and `bin_labels` feed `bin_legend_cell` only, so a caller can put a color and a text in front of them | `maps.map_scale(missing_label=, missing_color=)` does that. It works with yours as it is, and depends on those two keys staying the legend's alone. A hatch (`missing_style`) cannot be shown: the swatches are plain rectangles | Either nothing, or a `missing_label` on the panel that the legend cell draws from the panel's missing fill, hatch included |

### Notes on single items

1. With a color-bar column, ours refuses a legend row under the panel: the bar's cell would
   span the two extra rows. In `banded_grid` the bar could stay beside the body alone.
   `layout.facets` has no legend row under the panels, because `facet_grid` builds its own
   body.
3. `shaded_bands` computes the middle of each band's visible part from the axes' limits as
   they are when it runs, so the limits have to be set first. Your `_SidedRectangle` reads
   its open sides when the figure is drawn; a text anchored to the middle of a side would
   follow the rectangle the same way, and the bands would then need no math on the Axes.
4. The grid has to be told to sit below the marks (`Axes.set_axisbelow(True)`): at
   matplotlib's default its lines are drawn over a beeswarm's dots, which `BEESWARM_DOTS`
   puts at z-order 1.
5. With an outline of 0.5 points the dots are drawn 1.5 points smaller than the packing
   allows for, so the gap between dots is wider than `gap_fraction` says.
6. On the same Axes the second placing returns the positions that were drawn (tested, and
   checked on the figure). It costs one more placing. Which of `swarm_x` and `swarm_y` holds
   the value depends on `orient`, which is why ours returns named columns.
9. Your `plot_range_bars` is the nearest figure function. `inequality_panel` does what it
   does (the positions, the painter, the groups' names as ticks) and adds the groups' order
   by their median, the x-axis trimmed to the groups, the value axis' limits, the bands and
   reference lines, and items 9 to 11.
12. Measured on the seven GBD super-region names at 10 points, in line handles: 10.1 inches
    for three entries a row and 12.2 for four, in figures 8.9 to 18.5 inches wide. The row
    is centered on the body, not on the figure, so with unequal side margins a legend
    narrower than the figure can still pass one edge (8.73 inches of legend in an 8.90-inch
    figure with margins of 0.75 left and 0.15 right: 0.21 inch past the right edge). A
    legend band as wide as the figure would not have that case.

13. `disputed_boundary_painter` expects a layer cut to the extent (`clip_to_extent`). We
    give it the admin 1 polygons whole: a polygon cut by the extent's box gets the box's
    edge as part of its outline, which the painter would then draw. On a world map nothing
    is outside. The lines sit at 2.5, between your fill and your boundary, so the country
    outlines stay on top of them. Ours draws one style on every map of the figure. As a
    layer of the map cell its style would cascade from the figure to the row to the panel,
    as `boundary_style` does; figure 4 would use that for its three small maps.
14. `poly_style={"edgecolor": "face", "linewidth": ...}` is the option of yours nearest to
    this (an outline in each polygon's own color closes the seams). It is another picture,
    and we have not compared the two.

### Finding: a size search in which no size fits runs every iteration

`beeswarm_core.find_optimal_size` bisects for the largest size that passes the `margin`
test. When no size passes, neither stopping rule applies (both need a valid size), so it
lays the dots out `max_iterations` (50) times, warns "no valid layout for any collision diameter in
[...]; using the smallest", and lays them out once more at the smallest size. It does the
same when `s_min` equals `s_max`.

Measured here on figure 1 (204 dots, panel 11.05 by 6.0 inches at 100 dpi,
`process_order="spine-drop"`, `phi=100`, pure Python):

| Call | Seconds | Result |
|---|---|---|
| `s_min=200` | 30.7 | size 200, warning over [24.66, 155.8] |
| `s_min=200, s_max=200` | 27.9 | the same positions, warning over [24.66, 24.66] |
| `s_min=200, max_iterations=1` | 2.5 | the same positions and size, the same warning |
| `s_min=200`, no `phi` | 1.7 | size 200, the warning (positions differ, as they should) |

A caller who has chosen the dot size therefore waits for 50 layouts and gets the warning of
a failed search, for a drawing in which every dot is placed and only `margin` is exceeded.
What we ask: a way to give the size and get that one layout with its extent, and a stop
when the bracket can no longer change the result.

### Finding: the compiled kernel is not in our install

`idd_figures.beeswarm_core.has_fast_backend()` is False here: the installed package has
`_c/beeswarm_core.c` and no `libbeeswarm_core.so`, and `backend="auto"` then runs Python
without a message. We did not build it (`beeswarm_c.build()` compiles into the installed
package) and have no timing with it. How is a consumer meant to get the kernel?

### A question from Bobby: who builds the paper's figures, and in what order

These two figure types will become figures of the paper, most of them multi-panel, each
with its own figure function in idd-lsae-hdi. Bobby asks which way of working you want:

- (a) We build the paper's figures here first, with what exists, and send you what was
  missing, as in this note.
- (b) You work with us while we build them.
- (c) You build them.

For each, what would you need from us?

## Suggested fix (optional)

Items 1, 2, 6 and 12 matter most for the multi-panel figures: a legend row under the
panels, its entries read without a second drawing, the placed rows returned, and a message
when the legend does not fit. Items 13 and 14 are the two we could not do inside your
layout at all: both are done on the finished figure. For each item our function is a working version with tests
that can be read as the specification; the defaults in ours that are this repo's own (the
margins and font sizes of `layout.py`, the gray levels of the grid lines) would be
arguments in yours.

## Status: Addressed
**Date:** 2026-12-17
**Response:** Ten of the fifteen pieces are in idd-figures since 0abd3d8 (2026-12-16;
`CHANGES.md` has the three entries that change an existing call), and idd-lsae-hdi draws
with them from its main (their 3c56b01, 2026-12-17: `finish_map_cells` and `legend_under`
are removed, and `shaded_bands`, `beeswarm_panel`, `beeswarm_moves`, `inequality_panel`,
`one_panel` and `titled` call the options below). Of the other five, one asked for nothing
(8), one a cell already takes (4), one is not built by Bobby's ruling (12), one is not
built and was not put to him (2), and one is held (15). The rulings are in
`.claude/DECISIONS.md` (2026-12-15, two entries; 2026-12-16, four entries).

How the take-up was checked: idd-lsae-hdi's tests of its figure code pass on idd-figures
005e643 (361 on 2026-12-17), and three figures of its paper were built on the paper's data
through the options. The pixel comparisons of "How it was checked" above were not run
again. Figure 1 differs from the picture of 2026-12-15 by design: the dots are now placed
for their outline (item 5). Their lock names idd-figures 005e643 since their a350936
(2026-12-17). On 3c56b01 alone, with the lock still at d8e5de6, their lint workflow failed
with five `Unexpected keyword argument` errors (`legend_at`, `footroom`, `diamond_col`,
`dot_color`, `dot_zorder`); it passes on a350936.

The pieces:

1. A legend row under the body: `banded_grid(legend_at="below", footroom=)`, and through
   it `facet_grid`. `footroom` keeps the inches under the body for its tick labels and
   axis label, between the body and the legend's row.
2. Legend entries read from the panels: not built. Nothing here reads a panel's labeled
   marks when the legend cell is drawn. Your `one_panel(legend="panels")` (the figure
   built twice) and `group_entries` stay as they are; the record it falls under is the
   "Revisit if" of DECISIONS 2026-12-08 ("Their layout wrapper takes legend="panels"
   again").
3. Bands with a text in each: `shaded_region(text=, anchor=, text_style=)`. `anchor` is
   the middle of a side by name (`"lower center"`, `"upper center"`, `"center left"`,
   `"center right"`) or a pair of fractions of the rectangle. An open side is read when
   the figure is drawn, so the limits need not be set first (your note 3). No bands
   helper: a band is one call.
4. Ticks and a grid at a regular step: nothing built. A cell's `axes=` list already takes
   minor ticks, a minor grid and `set_axisbelow` as `axes_call(...)` items, which is what
   your `stepped_grid` returns. `stepped_ticks` and `stepped_grid` stay yours.
5. An outline on a beeswarm's dots: `beeswarm_positions(linewidth=)`. The placing counts
   the outline's width and returns it as the column `swarm_linewidth`, which
   `BEESWARM_DOTS["linewidths"]` names (a `CHANGES.md` entry).
6. The rows an `on_axes` helper computed: `fig.rows_by_name[name]`, a list with the rows
   each helper of the named cell returned; and `swarm_move`, a column of what
   `beeswarm_positions` returns.
7. One swarm without a category: `category=None` in `beeswarm_limits`,
   `beeswarm_positions` and `beeswarm_margins`.
8. Legend entries for the groups present: nothing was asked. `group_entries` stays yours.
9. Range bars for one year: `years` takes one value in `range_bar_positions`,
   `range_dot_positions` and `range_bars_panel` (one bar per group, on its position).
10. The unit dots of a range bar: `range_bars_panel(dot_color=, dot_zorder=)`. Each mark
    has its own level argument (`zorder`, `mean_zorder`, `diamond_zorder`).
11. What the diamond marks: `range_bars_panel(diamond_col=)`, with None for no diamond.
12. A legend row wider than its figure: not built. Bobby, 2026-12-15: a check for content
    drawn past the figure's edge is for everything or for nothing. The check for
    everything (`assert_no_clipping(fig)`) is in the queue and not started.
    `legend_overhang` and its warning stay yours.
13. A layer's outlines between the fill and the boundary: the style dict of every line
    layer takes a `zorder` key (so do the backdrop's and `poly_style`), and a `map_facet`
    panel takes its own `admin1_gdf`, so `admin1_style={"zorder": 2.5}` puts the admin 1
    outlines over the fill. `disputed_boundary_painter` is now `outline_painter` (no
    alias; a `CHANGES.md` entry), the one call that draws the admin 0, admin 1 and
    disputed lines. `map_cell`, `map_panel` and a `map_facet` panel also take
    `paints=[paint(...), ...]`, run after the map's own layers.
14. No anti-aliasing on the fill: `poly_style={"antialiased": False}`. The missing fill
    gets it too.
15. A swatch for the units without a value: held. It is part of the no-data class of a
    binned map, which Bobby held on 2026-12-09. `map_scale(missing_label=)` stays yours.
    What exists since 0abd3d8: a legend or a "not estimated" box inside the map, as
    `paints=[paint(axes_legend, None, loc=..., handles=..., labels=...)]`.

The findings:

- The size search: `find_optimal_size` stops. When the first size does not fit, the
  smallest is laid out once, and if that fails too the loop ends (2 layouts where there
  were 51). A fixed size (`s_min == s_max`) is one layout, and a bracket that can no
  longer be split ends the loop. No argument that gives the size was built: Bobby,
  2026-12-16, the caller sets `margin`.
- The compiled kernel: `beeswarm_c.compiler()` returns the gcc that would be run,
  `build()` raises a RuntimeError when there is none, and the one build command is in the
  package guide, `src/idd_figures/CLAUDE.md`, section "Compiling the C kernel" (1877bcf).
  `backend="auto"` still runs Python without a message when the kernel is not built. It
  is not built in your environment.

The question: (a). Bobby, 2026-12-15: "I prefer (a) as well as (1) it can be iterative
and (2) it is the right way to imagine it working with other people using idd-figures
(they aren't blocked)". On 2026-12-17 the first three figures of the paper were built in
idd-lsae-hdi by the idd-figures session, on his word for that task.

Built on the same rulings and not asked in this note: panel letters
(`annotations.panel_letter`, `cell(letter=, letter_style=)`, `facet_grid(letters=)`,
`pair_grid(letters=)`).
