# Who does what in a figure: caller, layout, painter

A figure made with idd-figures is the work of three things. This page says what each one
is, what it is given, and how the work of a figure is divided among them. It also lists
every painter, and the helpers, with the facts a caller needs.

State of this page: 2026-12-10.

## The three things, and helpers

| | What it is | What it has |
|---|---|---|
| **Caller** | The function that makes one figure: in a consumer repo, or one of idd-figures' own (`plot_lines`, `map_panel`, `idd_beeswarm`). | The rows, and the choices: which rows, their order, the colors, the bins, the limits, the ticks, the text. |
| **Layout** | The code that makes the Figure and its Axes. It has two levels. The **grid** sizes the figure, places every Axes and splits rows into panels. The **cell** sets up one Axes and runs its painters. | The Figure and the Axes. |
| **Painter** | A function that is handed an existing Axes and rows of data. It adds marks to that Axes and returns. | The marks. |

**Helpers** are the math functions idd-figures provides (bin counts, wedge angles, the
positions of a beeswarm's dots). A helper returns values and draws nothing.

## The rule: a painter does no math

> A painter is handed an existing Axes and rows of data. It adds marks to that Axes and
> returns.

This is the one hard rule on this page (rulings of 2026-12-10: a painter does no math, and
arithmetic is math). Every position, length, size, angle, count, order and z-order level
that a mark shows is in the rows and arguments the painter is handed, in the form the
matplotlib call takes, and so is a color that has to be computed (the tone of a text
against its cell). The math is done before the painter is called, with a helper.

A painter's code holds no arithmetic: no `+`, `-`, `*`, `/` or `**`, and no call that
reduces or reorders numbers (a sum, a mean, a minimum, a rounding, a sort).
`tests/lib/painters/test_no_arithmetic.py` reads the painters' source and fails on one.

What a painter does with what it is handed:

- It passes the values to matplotlib as given: the two ends of an interval to `vlines`; a
  wedge's two angles as its path and its size as the marker size; a cell's four edges as
  the corners of its rectangle; an arrow's tail and step to `quiver`; the two ends of a
  mean tick to `hlines`; a value as a color through the `cmap` and `norm` it is given.
- It selects rows and looks up style: the rows of one series, the rows a boolean column
  marks, a series' color in `colors`.
- It compares, to refuse rows that break its data contract: a histogram's bins that do not
  adjoin, two rows for one cell of a table.

What follows for the values a painter is handed:

- A size is the size matplotlib draws. A marker's is in points squared: `pie_wedges`
  returns `wedge_s` and `full_s`, and the cap of an interval is `cap_s`.
- A shift is the shift matplotlib takes: `corner_text(offset=(4, -4))` is 4 points right
  and 4 down, written by the caller (each corner has a default that puts the text inside).
- Where one mark of a painter sits over another, each has its own level argument whose
  default puts it there (`histogram_panel(zorder=1, outline_zorder=2)`,
  `trajectory_panel(zorder=2, marker_zorder=3, end_zorder=4)`), or the painter draws the
  lower one first at the same level (a line's band, a pie's ring, a bar's interval). No
  level is computed from another: a mark raised with `zorder` does not take the others up
  with it.
- A check that needs arithmetic is the helper's: whether an arrow's shares are on the
  Axes' scale is seen to by `arrow_steps`, which scales them.
- A place given in fractions is passed on as it is, because matplotlib has those
  coordinates (ruling of 2026-12-16): a panel's letter at `(x, y)` in fractions of the Axes
  (`panel_letter`), the text of a shaded region at fractions of its rectangle
  (`shaded_region(anchor=(0.5, 0.1))`). The painter computes no data position from them.

The `plot_*` figure functions that live in the painter modules (`plot_lines`,
`plot_range_bars`, `plot_trajectory`, `plot_scatter`) are callers: they run the helpers.

## The recommendation: who does the rest

> If the caller can do it, the caller does it. If not, and the layout can, the layout does
> it. If not, the painter does it.

"Can" means "has what the work needs". The caller has the rows and its choices; the layout
has the Figure and the Axes; a painter has the marks.

| Work | Recommended in |
|---|---|
| Choosing rows, order, colors, bins, limits, ticks, labels | caller |
| Math on rows: bin counts, hexagon counts, wedge angles, noise added to positions, where stacked bars and bands start, the place of a table's cells, the classes of a binned map | caller, with a helper |
| Figure size, the position of every Axes, splitting rows into panels | layout (grid) |
| Putting the scale, limits, ticks, labels and grid on an Axes; the order of the painters | layout (cell), from the values the caller passes |
| Math that needs the Axes: where a beeswarm's dots go, where a ternary point falls on the page | layout (cell), with a helper |
| Drawing marks | painter |

This order is a recommendation, as is the rest of this page: where there are two ways to
make a figure, it says which one is the standard. A figure that needs something else may
come up, and it is then built the way it needs, within the rule above. Every option has a
default, and every default can be changed.

## The caller

The caller prepares the rows, runs the helpers whose math needs only rows, and describes
each cell: its painters in order and the values for its Axes. It names the helper and the
painter itself; neither is hidden behind a wrapper.

```python
from idd_figures.lib.helpers.histogram import histogram_bins
from idd_figures.lib.layouts.grids import cell, grid, paint, panel_grid
from idd_figures.lib.painters.annotations import reference_lines
from idd_figures.lib.painters.histogram import histogram_panel

bins = histogram_bins(frame, value="age", bins=20)          # math on rows: the caller, with a helper
spec = grid(
    (1, 1),
    [
        cell(
            (0, 0),
            [                                                # the painters, in order
                paint(histogram_panel, bins, color="0.4"),
                paint(reference_lines, None, v=frame["age"].median()),
            ],
            xlabel="Age (years)",                            # values for the Axes
            ylabel="People",
            xlim=(0, 100),
        )
    ],
)
fig = panel_grid(spec, figsize=(5, 3.5))
```

A caller that makes its own Axes (`fig, ax = plt.subplots()`) does the cell's work itself:
it sets the values on the Axes, then calls the painters. idd-figures' one-panel figure
functions (`plot_lines`, `plot_scatter`, `plot_trajectory`, `plot_range_bars`,
`plot_composition`, `idd_beeswarm`) are callers of this kind, which is why they take
`xlabel`, `ylabel` and `title` and run helpers (`plot_lines` orders the rows,
`plot_range_bars` places the bars), and the painters do neither.

## The layout

### The grid

`panel_grid`, `inch_grid`, `banded_grid`, `facet_grid` and `pair_grid`
(`idd_figures.lib.layouts.grids`), and for maps `map_panel` and `map_facet`
(`idd_figures.lib.layouts.maps`). Every Axes is placed from declared
sizes. The layouts do not call `tight_layout` or `constrained_layout` and figures are saved
with `bbox_inches=None`: nothing is measured after drawing, and a band or margin that is
too small for what is drawn in it is made larger by the caller. The sizing math (a map
row's height from its extent, a figure's size from its panels) is the layout's own.

### The cell

`cell(at, content, ...)` takes the values the caller chooses for the Axes:

| Argument | Value |
|---|---|
| `xscale`, `yscale` | a scale name, or a dict of `Axes.set_xscale` arguments |
| `xlim`, `ylim` | `(low, high)`, or a dict of `Axes.set_xlim` arguments |
| `xticks`, `yticks` | tick positions, or a dict of `Axes.set_xticks` arguments (`helpers.ticks.category_ticks` makes the one that names categories) |
| `xlabel`, `ylabel` | the text, or a dict of `Axes.set_xlabel` arguments |
| `grid` | `True`, `False`, or a dict of `Axes.grid` arguments |
| `axes` | a list of `axes_call(method, *args, **kwargs)` for anything else the Axes can be told: `axes_call("invert_yaxis")`, `axes_call("margins", x=0)`, `axes_call("xaxis.set_major_formatter", formatter)` |
| `title`, `title_kwargs`, `projection`, `sharex`, `sharey`, `name` | the Axes' own |
| `letter`, `letter_style` | the panel's letter (the "a" of Figure 1a), for any cell with an Axes, and the arguments of `annotations.panel_letter` that place and style it: `x` and `y` in fractions of the Axes ((0.02, 0.98) unless given), `fontsize`, `ha`, `va`, other text options |

`content` is `paint(painter, rows, **options)`, a list of them, a nested grid, or a
`label` / `legend` / `colorbar` / `blank` slot.

What the cell does, in order:

1. Sets the scale.
2. Makes the calls its content asks for (a map's extent and aspect; a bin legend's frame
   turned off).
3. Puts the caller's values on the Axes.
4. Runs each painter in turn. Rows given as `on_axes(helper, rows, ...)` are computed by
   `helper(ax, rows, ...)` just before their painter, when the limits and the size of the
   Axes are final. A cell with a `name` keeps them: `fig.rows_by_name[name]` is the list of
   what the cell's helpers returned, in the order of its painter calls (a beeswarm's dots
   as they were placed are `fig.rows_by_name[name][0]`).
5. Puts on the title and, when the cell has one, its letter (`annotations.panel_letter`).

Nothing else is set on the Axes after its painters have run.

Some content needs something of its cell. A bin legend needs an Axes with the frame and
ticks off, which the caller gives as a value, with the helper and the painter named:

```python
cell(at, paint(bin_legend_panel, bin_swatches(colors, labels)),
     axes=[axes_call("axis", "off")])
```

`bin_legend_cell(colors=colors, labels=labels)` is the same two calls with that value
attached (step 2 above). A color bar is the layout's and no painter draws one:
`colorbar(mappable, ...)` fills its cell, and `colorbar(mappable, inset=(left, bottom,
width, height), bar_calls=[axes_call(...)])` draws the bar in that part of its cell and
makes the listed calls on it. `bin_legend_cell(mappable=..., use_colorbar=True)` builds
the second form.

A map needs a cartopy projection, and its extent and its aspect set before the painters
run; `map_axes_calls(extent)` is the list of those calls:

```python
cell(at, paint(map_cell_painter, None, extent=extent, gdf=gdf, value_col="value"),
     projection=ccrs.PlateCarree(), axes=map_axes_calls(extent))
```

`map_cell(gdf, "value", extent=extent, ...)` builds this content with the projection and
the calls attached, and cuts a `disputed_gdf` to the extent
(`helpers.maps.clip_to_extent`), which a caller writing the cell out does itself.
`map_panel` and `map_facet` build their cells with it.

A map's Axes takes further painter calls like any other: `map_cell(..., paints=[paint(...),
...])`, `map_panel(paints=[...])` and a `map_facet` panel's `"paints"` run them in order
after the map's own layers (a legend inside the map with `axes_legend`, another outline
layer with `outline_painter`). A caller writing its own grid can also put them in the
cell's list: `cell(at, [map_cell(...), paint(...)])`.

Each layer of a map is drawn at a level (`zorder`) that is the `zorder` key of its style
dict: `admin1_style={"zorder": 2.5}` puts the admin 1 outlines over the fill (2) and under
the boundary (3). The module docstring of `painters.maps` lists the levels a map has when
no style gives one.

A limit with one end given (`ylim=(0, None)`, `ylim={"bottom": 0}`) leaves the other end to
the data, which is known once the painters have run. The cell sets such a limit after
every painter of the figure; a painter, and rows computed with `on_axes`, do not find it
set.

`facet_grid` takes the same values for every panel (`xlim=`, `ylim=`, `xticks=`, `yticks=`,
`grid=`, `axes=`, `xscale=`, `yscale=`), each a value or a function of the panel. Its
`painter` is one painter or a list of layers `(painter, options)` /
`(painter, options, data)`. Its `letters=` gives the panels their letters, in the panels'
order (`"abcd"`), or as a function of the panel; `pair_grid` takes `letters=` too, and a
map panel has `panel_letter`.

## Painters

> A painter is handed an existing Axes and rows of data. It adds marks to that Axes and
> returns.

A painter does no math (the rule above) and sets nothing on the Axes: no label, tick,
limit, scale, extent, aspect or face color. Its module docstring states four things:

- the **math** that has to be done before it can draw;
- the **helper** that does that math, and where running it is recommended;
- the **data contract**: the rows it is handed;
- the **Axes precondition**: what has to be true of the Axes when it is called.

A painter that calls other painters is a painter (`layers_panel`, `map_cell_painter`).
`layers_panel` draws several painter calls as one; in a grid the standard form is the
cell's list of `paint(...)` calls.

Modules are under `idd_figures.lib.painters`.

| Painter | Math before it can draw | Helper (recommended in) | Rows it is handed | Axes precondition |
|---|---|---|---|---|
| `lines.lines_panel` | the order of each line's points, when the rows are not in it | `helpers.order.sort_within` (caller) | one row per point of a line, in the order the points are joined: x, value; optionally the two ends of a band and the line's series | none |
| `scatter.scatter_panel` | none for a plain scatter. Optional: a size computed from a column; noise on the positions; a beeswarm's positions; a ranked strip's positions | `style.size_by_logpop` (caller); `helpers.scatter.jitter` (caller); `helpers.beeswarm.beeswarm_positions` (cell); `helpers.strip.strip_positions` (caller) | one row per dot: two positions; optionally a size (points squared), a group or a value to color by | none. For a beeswarm: both limits set |
| `trajectory.trajectory_panel` | the order of each path's points, when the rows are not in it | `helpers.order.sort_within` (caller) | one row per point of a path, in path order: two positions; optionally the path's group and a column that marks the two ends | none |
| `histogram.histogram_panel` | the bin counts | `helpers.histogram.histogram_bins` (caller) | one row per bin: left edge, right edge, height; bins in order and adjoining | none |
| `polygons.polygons_panel` | none of its own. For a hexbin: the hexagons and their counts | `helpers.hexbin.hexbin_bins` (caller) | one row per vertex: two positions and the polygon it belongs to; optionally one value per polygon | each axis on the scale the vertices were computed for |
| `pies.pies_panel` | each wedge's two angles, its sweep and its size in points squared | `helpers.pies.pie_wedges` (caller) | one row per wedge: the pie's position, the wedge's part, `start`, `end`, `sweep`, `wedge_s`; for a ring, `full_s` | limits that hold the pies (their extent in points is not part of the data limits) |
| `heatmap.heatmap_panel` | each cell's four edges and its centre; the tone of a text written on a cell | `helpers.heatmap.heatmap_cells`, `helpers.heatmap.text_tones` (caller); `helpers.ticks.category_ticks` for the names (caller) | one row per cell: `left`, `right`, `bottom`, `top`, its value; for a text, its centre and optionally the text's color | none |
| `bars.bars_panel` | each bar's position, start and width | `helpers.bars.bar_positions` (caller); `helpers.ticks.category_ticks` for the names (caller) | one row per bar: value, position, start, width; optionally series and the two ends of an interval | none |
| `bars.range_bars_panel` | the statistics (the caller's own); each bar's position beside its group's tick and the two ends of its mean tick; the noise on the unit dots | `helpers.bars.range_bar_positions`, `helpers.bars.range_dot_positions` (caller); `helpers.ticks.category_ticks` for the names (caller) | one row per group and pair value (`years` is a pair, or one value for one bar per group): position, `tick_left`, `tick_right`, lo, hi, mean, and the column the diamond marks (`diamond_col`, `med` unless given; None for no diamond); optionally the unit values, with their positions, in a second frame | none |
| `areas.areas_panel` | where each band starts and ends | `helpers.areas.stack_bands` (caller) | one row per series and x: bottom, top | none |
| `composition.composition_panel` | none | | one row per point: three shares and a value to color by | a ternary Axes (`projection="ternary"`); the corners' names are the cell's `axes=layouts.composition.corner_labels(top, left, right)` |
| `composition.composition_arrows_panel` | both ends of each arrow on the Axes' scale, and the step from its tail to its head | `helpers.composition.arrow_steps` (caller) | one row per arrow: three shares at the tail, summing to the Axes' `ternary_sum`, and the three parts of the step | a ternary Axes |
| `maps.map_cell_painter` and the four it calls (`basemap_painter`, `choropleth_painter`, `raster_painter`, and `outline_painter`, which draws every outline layer: the admin 1 lines, the boundary overlay, the disputed lines) | the classes of a binned map: each value's bin, the bins' colors and labels; an outline layer that reaches past the map (the disputed lines) cut to the extent | `bins.clip_to_bins`, `bins.map_bin_labels`, `colors.binned_colormap`, `helpers.maps.clip_to_extent` (caller; `map_cell` runs the last) | prepared GeoDataFrames or a 2-D array | a cartopy GeoAxes with its extent and aspect set (`layouts.maps.map_axes_calls(extent)`; a cell built with `layouts.maps.map_cell` has them) |
| `legend.bin_legend_panel` | the bins' colors and labels; each swatch's rectangle and its label's place | `colors.binned_colormap`, `bins.map_bin_labels`, `helpers.legend.bin_swatches` (caller) | one row per swatch: left, bottom, width, height, color; optionally label, label_x, label_y | an Axes of its own with the frame and ticks off (the cell's `axes=[axes_call("axis", "off")]`; `layouts.grids.bin_legend_cell` attaches it) |
| `annotations.reference_lines`, `shaded_region`, `interval_bars`, `point_labels`, `corner_text`, `panel_letter`, `axes_legend` | none: the positions, texts, marker sizes (`cap_s`), shifts in points (`offset`) and fractions (a letter's place on the Axes, a shade's text on its rectangle) are the caller's values. For `point_labels` on a ternary Axes: where each point falls on the page. For `interval_bars` on a ranked strip: each row's position and the two ends of its span | `helpers.beeswarm.beeswarm_margins` for a beeswarm's fitting lines (caller); `helpers.composition.ternary_xy` (cell); `helpers.strip.strip_positions` (caller) | values, or one row per mark | none |

No painter orders the rows it is given: a line or a path joins its points in the order of
the rows.

## Helpers

A helper's docstring states four things: what it does, what it takes, what it returns, and
where running it is recommended. The recommendation is the first of caller and layout that
has what the helper takes: a helper that takes rows is recommended in the caller, one that
takes the Axes in the layout's cell (`on_axes`). No helper is run by a painter (the rule
above). The examples in this repository run each helper where it is recommended. Nothing
fails when a helper is run by the other of the two, as long as what it needs is in place:
`beeswarm_positions` can be called by a caller that holds an Axes whose limits are already
set.

Modules are under `idd_figures.lib`. The table has every function of `lib.helpers`, and
from the older modules (`bins`, `colors`, `numbers`, `style`, `frames`, `layouts.geometry`)
the ones a painter's docstring points to; those modules hold more (color ramps, number
formats, legend handles), described in their own docstrings.

| Helper | Does | Takes | Returns | Recommended in |
|---|---|---|---|---|
| `helpers.histogram.histogram_bins` | counts a column into bins | rows; the column; bins, weights, density, the axis scale, `by` | one row per bin: `left`, `right`, `height` | caller |
| `helpers.hexbin.hexbin_bins` | counts rows in hexagonal bins (matplotlib's own binning) | rows; the two columns; gridsize, extent, mincnt, the axes' scales, `by` | one row per vertex: `bin`, the two columns, `count` | caller |
| `helpers.pies.pie_wedges` | turns each pie's values into angles and sizes | one row per wedge; position, part, angle and radius columns; the full radius in points | the rows with `start`, `sweep`, `end`, `size` (the share of the full radius), `wedge_s`, `full_s` (marker sizes) | caller |
| `helpers.scatter.jitter` | adds seeded uniform noise to columns | rows; `{column: half-width}`; seed | the rows with those columns moved | caller |
| `helpers.ticks.category_ticks` | pairs positions 0, 1, 2, ... with category names | the names in drawing order; `reverse`; text options | a dict for a cell's `xticks=` / `yticks=` | caller |
| `helpers.beeswarm.beeswarm_limits` | the limits a beeswarm is placed in | rows; value column, and the category column (None for one swarm); stretch, margin, orientation | `{"xlim": ..., "ylim": ...}` | caller |
| `helpers.beeswarm.beeswarm_positions` | places a beeswarm's dots without overlap and finds their size | the Axes with its limits set; rows; value column, and the category column (None for one swarm); `linewidth`, the width in points of the outline the dots are drawn with; engine options | the rows with `swarm_x`, `swarm_y`, `swarm_size`, `swarm_move` (how far the dot sits from its value, along the value axis) and `swarm_linewidth` | layout (cell), with `on_axes` |
| `helpers.beeswarm.beeswarm_margins` | the positions of the lines the dots are fitted to | rows; category column; margin | `{"centres": [...], "margins": [...]}` | caller |
| `helpers.bars.bar_positions` | places each bar of a bar chart in its category's slot, stacked or side by side | one row per bar: category, value; optionally series, a base, the two ends of an interval; the orders, `width`, `offset`, `by` | the rows that are drawn, in drawing order, with `position`, `start`, `width` (and `interval_lo`, `interval_hi`) | caller |
| `helpers.bars.range_bar_positions` | places each range bar beside its group's tick, or on it when there is one bar per group | one row per group and pair value; the pair values (or one value), the group order, the bar width | the rows listed, in drawing order, with `position`, `tick_left`, `tick_right` | caller |
| `helpers.bars.range_dot_positions` | the same positions for the unit values, with seeded uniform noise | one row per unit value; the same arguments, `spread`, `seed` | the rows listed, with `position` | caller |
| `helpers.areas.stack_bands` | stacks the series of an area chart at each x | one row per series and x: a height of zero or more; `hue_order`, `by` | the rows in drawing order, with `bottom`, `top` | caller |
| `helpers.order.sort_within` | sorts rows by one or more columns inside each group; the groups stay where they first appear | rows; the columns to sort by; the columns that name the group | the rows, reordered | caller |
| `helpers.strip.strip_positions` | ranks the rows of a strip, gives each its position and finds the lowest and the highest of its values | one row per unit, with a column per value; the value columns, the column to rank by, `ascending`, `start` (the first position) | the rows in the order of their positions, with `position`, `span_lo`, `span_hi` | caller |
| `helpers.heatmap.heatmap_cells` | gives each cell of a table its place, the first row on top | one row per cell: its column, its row; the orders, `by` | one row per cell (an empty cell is added), with `column`, `row` (its centre) and `left`, `right`, `bottom`, `top` | caller |
| `helpers.heatmap.text_tones` | chooses a dark or a light text for each cell from the luminance of the cell's color | rows; the value column; the `cmap` and `norm` the painter is given | the rows with `text_color` | caller |
| `helpers.composition.scale_shares` | scales triples of shares to one sum | rows; one or more triples of columns; the sum | the rows with those columns scaled | caller |
| `helpers.composition.arrow_steps` | scales the two ends of each arrow to one sum and subtracts the tail from the head | one row per arrow; the tail's and the head's triple of columns; the sum | the rows with both triples scaled and `step_top`, `step_left`, `step_right` | caller |
| `helpers.composition.ternary_xy` | where each row's three shares fall in the plane of a ternary Axes | the ternary Axes; rows; the three columns | the rows with `x`, `y` | layout (cell), with `on_axes` |
| `helpers.maps.clip_to_extent` | cuts geometries to a map's extent | a GeoDataFrame; the extent | the GeoDataFrame, cut | caller (`map_cell`, `map_panel` and `map_facet` run it on a `disputed_gdf`) |
| `helpers.legend.bin_swatches` | lays the swatches of a bin legend across an Axes, each label under its swatch | the bins' colors and labels; spacing and margins as fractions of the Axes | one row per bin: `left`, `bottom`, `width`, `height`, `color`, `label`, `label_x`, `label_y` | caller |
| `helpers.legend.legend_entries` | turns the arguments a painter is called with into legend entries that look like its marks; the legend's version of an argument is the plot's wherever it is not given | the painter; `look`, the keyword arguments of its call; `legend_look`, the ones that differ in the legend; `mark`, for a painter that draws several; `label`, for a mark with no name | `(handles, labels)` | caller |
| `helpers.legend.join_entries` | puts the entries of several calls in one legend | `(handles, labels)` pairs, in the legend's order | one `(handles, labels)` pair | caller |
| `bins.clip_to_bins`, `bins.categorical_from_bins`, `bins.map_bin_labels` | a value's bin; the bins' labels | values; bin edges | binned values; labels | caller |
| `colors.binned_colormap`, `colors.categorical_scale`, `colors.category_codes` | a colormap and norm for bins or categories; a category's position | bin edges or categories | colormap, norm, colors; codes | caller |
| `numbers.shared_scale`, `numbers.resolve_scale` | one unit multiplier for a set of values | values | `(multiplier, suffix)` | caller |
| `style.size_by_logpop` | marker sizes from a population-like column | values | sizes | caller |
| `frames.level_order`, `frames.panel_slice`, `frames.flagged` | the levels of a column in drawing order; one panel's rows; the rows a boolean column marks | a column or rows | a list; rows | caller (the layouts use them too) |
| `layouts.geometry.bounds_extent`, `extent_aspect`, `map_row_height`, `panel_width`, `solve_figure` | a map's extent and the sizes that follow from it | geometries; extents; sizes in inches | extents; inches | layout |

## Examples

Each mark that needs math is two calls: the helper, then the painter.

```python
from idd_figures.lib.frames import level_order
from idd_figures.lib.helpers.bars import bar_positions
from idd_figures.lib.helpers.beeswarm import BEESWARM_DOTS, beeswarm_limits, beeswarm_positions
from idd_figures.lib.helpers.heatmap import heatmap_cells, text_tones
from idd_figures.lib.helpers.hexbin import hexbin_bins
from idd_figures.lib.helpers.pies import pie_wedges
from idd_figures.lib.helpers.ticks import category_ticks
from idd_figures.lib.layouts.grids import cell, on_axes, paint
from idd_figures.lib.painters.bars import bars_panel
from idd_figures.lib.painters.heatmap import heatmap_panel
from idd_figures.lib.painters.pies import pies_panel
from idd_figures.lib.painters.polygons import polygons_panel
from idd_figures.lib.painters.scatter import scatter_panel

# hexbin on a log x axis: the scale is given to the helper and to the cell
hexagons = hexbin_bins(cloud, x="income", y="index", gridsize=30, xscale="log")
cell(
    (0, 0),
    paint(polygons_panel, hexagons, x="income", y="index", polygon="bin", value="count"),
    xscale="log",
)

# a row of pies
wedges = pie_wedges(shares, x="slot", hue="part", angle="share")
cell(
    (0, 1),
    paint(pies_panel, wedges, x="slot", hue="part", colors=part_colors),
    xlim=(-0.5, 2.5),
    xticks=category_ticks(["North", "Center", "South"]),
    yticks=[],
)

# stacked bars: the helper puts category k at position k; the cell names the positions
placed = bar_positions(parts, x="country", value="value", hue="part")
cell(
    (1, 0),
    paint(bars_panel, placed, value="value", hue="part"),
    xticks=category_ticks(level_order(parts["country"]), rotation=45, ha="right"),
    ylabel="Deaths",
)

# a beeswarm: its positions need the Axes, so the cell computes them (on_axes)
cell(
    (1, 1),
    paint(
        scatter_panel,
        on_axes(beeswarm_positions, rows, category="group", value="value"),
        hue="kind",
        colors=kind_colors,
        **BEESWARM_DOTS,
    ),
    xticks=category_ticks(level_order(rows["group"])),
    **beeswarm_limits(rows, category="group", value="value"),
)

# a table with its values written in: one helper places the cells, one tones the texts
cells = heatmap_cells(table, x="year", y="cause")
cells = text_tones(cells, value="rate", cmap="magma")
cell(
    (2, 0),
    paint(heatmap_panel, cells, value="rate", cmap="magma", fmt="{:.2f}", text_color="text_color"),
    xticks=category_ticks(level_order(table["year"])),
    yticks=category_ticks(level_order(table["cause"]), reverse=True),   # first row at the top
)
```

## A consumer repo's own pieces

A repo that needs a mark, a layout or a figure function idd-figures does not have can
write it, under the rule and the recommendation above. If the piece is of use beyond that one figure,
the repo puts a note in idd-figures' `inbox/` and the piece is taken into idd-figures, so
that every repo draws with the same painters and layouts under the same division of work.
This applies to painters and layouts; a caller is specific to its figure and is taken in
less often.
