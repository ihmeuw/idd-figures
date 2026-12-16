# Changes a consumer has to act on

A consumer pins idd-figures by commit. This file lists, newest first, each commit after
50470f9 (2026-10-18) that makes an existing call fail or draw something else, with what the
caller writes instead. Additions (new painters, layouts and options) are not listed: the
commits of 2026-12-07 added many and left default calls drawing what they drew before
(compared pixel for pixel at the time); `integrations/idd-lsae-hdi/ledger.md` names them.

Every entry below applies one division of work, set out in `ROLES.md` (rulings of
2026-12-07 to 2026-12-10):

- The **caller** (a figure function) prepares the rows, runs the math that needs only the
  rows (with a helper from `idd_figures.lib.helpers`), and chooses the values of each Axes:
  limits, ticks, labels, grid.
- The **layout** makes the Figure and every Axes. Its cell puts the caller's values on the
  Axes (`cell(..., xlim=(0, 1), ylabel="Deaths", yscale="log")`) and runs the cell's
  painters in order.
- A **painter** is handed an Axes and rows of data and adds marks. It does no math and
  sets nothing on the Axes.

A second mark on the same Axes (a reference line, a shaded region) is a second painter
call. In a grid a cell takes a list of them:
`cell(at, [paint(painter, rows, **options), paint(other_painter, other_rows, **options)])`.
`layers_panel` draws the same list as one painter and still works.

The standalone figure functions (`plot_lines`, `plot_scatter`, `plot_trajectory`,
`plot_range_bars`, `plot_composition`, `idd_beeswarm`, `map_panel`, `map_facet`) make these
calls themselves
and draw what they drew before. A consumer that calls only those, with none of the options
an entry lists as removed, changes nothing, except for the default order (last entry).

## 2026-12-16 (0abd3d8; the kernel's entry, 1877bcf)

Additions made the same day (not listed, as above): a legend row under the panels
(`legend_at="below"`, `footroom=`), the rows a cell's helpers computed
(`fig.rows_by_name`), a beeswarm without a category and with the outline's width, range
bars for one year, a letter on every panel, a draw-order key in every map layer's style,
further painter calls on a map panel, and more anchors for a shaded region's text.

### `disputed_boundary_painter` is `outline_painter`

Removed: `painters.maps.disputed_boundary_painter` (an ImportError). The painter that drew
the disputed lines now draws every outline layer of a map under one name, and its own
defaults are a solid black line. `DISPUTED_OUTLINE` holds the arguments of the dashed grey
line:

```python
from idd_figures.lib.painters.maps import DISPUTED_OUTLINE, outline_painter

outline_painter(ax, clip_to_extent(disputed_gdf, extent), **DISPUTED_OUTLINE)
```

A caller that used the old painter to draw another layer over the fill (admin 1 lines at
level 2.5) needs no painter call for it now: `admin1_style={"zorder": 2.5}` on `map_cell`,
`map_panel` or `map_facet` moves the `admin1_gdf` layer there. `map_cell`, `map_panel` and
`map_facet` draw what they drew (compared pixel for pixel).

### `BEESWARM_DOTS` reads the outline's width from the rows

`BEESWARM_DOTS["linewidths"]` was the number 2.0 and is now the column name
`"swarm_linewidth"`, which `beeswarm_positions` returns (2.0 unless its `linewidth=` says
otherwise). A cell that paints `on_axes(beeswarm_positions, ...)` with `**BEESWARM_DOTS`
draws what it drew. Two cases change:

- Rows that this `beeswarm_positions` did not make (kept from an earlier run, or built by
  hand) have no such column, and the painter raises a KeyError. Place them again, or add
  the column.
- A caller that replaced `linewidths` in a copy of `BEESWARM_DOTS` to draw a thinner
  outline gets the outline it asked for, as before, on dots that were still placed for a
  width of 2.0. The width is now the placement's argument, and the dots follow it:

```python
paint(
    scatter_panel,
    on_axes(beeswarm_positions, rows, category="group", value="value", linewidth=0.5),
    **{**BEESWARM_DOTS, "edgecolors": "black"},
)
```

### `beeswarm_c.build()` without a compiler raises a RuntimeError

It raised the FileNotFoundError of the missing `gcc`. It now checks first
(`beeswarm_c.compiler()`), runs nothing and raises a RuntimeError that says there is no
compiler.

## 2026-12-10, second commit (2d4ac94)

Arithmetic is math (ruling of 2026-12-10, after f677a19). A painter's code now holds no
arithmetic operator and no call that reduces or reorders numbers, and
`tests/lib/painters/test_no_arithmetic.py` reads the painters' source for one. These
entries move the sums, differences and products the painters still held to the helpers, or
make the result an argument. Each replacement below draws what the old call drew (compared
pixel for pixel) unless its entry says otherwise.

### `pies_panel` takes each wedge's marker size

Removed from the painter (a TypeError): `max_radius=`, `size=`. `max_radius` is the
helper's (20 points by default, as the painter's was). `pie_wedges` now returns `end`,
`wedge_s` and `full_s` beside `start`, `sweep` and `size`, and the painter reads them
(`end=`, `s=`, `ring_s=` name the columns).

```python
wedges = pie_wedges(df, x="slot", hue="part", angle="share", max_radius=12.0)   # was the painter's
pies_panel(ax, wedges, x="slot", hue="part", ring=True)
```

A frame of wedges built without the helper needs `end` (`start` less `sweep`) and
`wedge_s` (the radius in points, squared; `full_s` for a ring).

With `zorder=`, the ring was half a level under the wedges. It now takes their level and
is drawn before them. The picture changes where another mark at that level was drawn
before the pies: the ring is now over it. `ring={"zorder": 2.5}` gives the ring a level of
its own.

### `range_bars_panel` takes the two ends of each mean tick

Removed from the painter (a TypeError): `bar_width=`. `range_bar_positions` returns
`tick_left` and `tick_right` with each bar's `position`, and the painter draws the tick
between them (`mean_tick=` names the two columns). A call through the helper drops
`bar_width=` from the painter's arguments and keeps it in the helpers'. A frame with the
caller's own positions needs the two columns. `plot_range_bars(bar_width=)` is as it was.

### `heatmap_panel` draws each cell between its four edges

`heatmap_cells` returns `left`, `right`, `bottom` and `top` beside `column` and `row`, and
the painter draws the rectangle between them (`edges=` names the four columns). `x` and
`y` name the cell's centre, where `fmt=` writes the value. A call through `heatmap_cells`
is unchanged. A frame with the caller's own positions and no edges raises a ValueError;
it needs the four columns (for a unit cell, the position less and plus a half). The
painter no longer requires whole-number positions, and a cell can be any size.

The cells are a `PolyCollection` with one value per row; they were the `QuadMesh` of
`pcolormesh`. Code that read the drawn matrix back from `ax.collections[0]` changes.

### `composition_arrows_panel` takes each arrow's tail and step

Removed from the painter (a TypeError): `end=`. A new helper scales both ends (as
`scale_shares` does) and returns the step from each tail to its head; the painter draws
`start` and `step=` (default `("step_top", "step_left", "step_right")`).

```python
from idd_figures.lib.helpers.composition import arrow_steps

arrows = arrow_steps(df, start, end)       # total= the Axes' ternary_sum when it is not 1
composition_arrows_panel(tax, arrows, start=start)
```

The painter no longer raises for shares that are off the Axes' scale (the check was a
sum). Arrows built without the helper are drawn as handed.

### `interval_bars` takes the cap's marker size

Removed (a TypeError): `capsize=`. `cap_s=` is the cap's marker size in points squared, as
`Axes.scatter` takes it: `capsize=3` is `cap_s=36` (twice the cap size, squared). In
`bars_panel`, `err_style={"capsize": 2}` is `err_style={"cap_s": 16}`.

### `corner_text` takes the text's shift from the corner

Removed: `pad=` (an AttributeError from matplotlib, which is passed the options the
painter does not know). `offset=(right, up)` is the shift in points; without it the text
is 4 points inside the corner, as it was. `pad=6` is:

| corner | `offset` |
|---|---|
| upper left | `(6, -6)` |
| upper right | `(-6, -6)` |
| lower left | `(6, 6)` |
| lower right | `(-6, 6)` |

### `shaded_region` centres its text on the rectangle as drawn

No call fails. The centred text (no `anchor=`) is placed by matplotlib at the middle of
the drawn rectangle. On linear axes that is where it was. On a log axis it was at the mean
of the two sides and is now halfway across the drawn rectangle.

The text was one z-order level over the rectangle. It is now at level 1 unless
`text_style={"zorder": ...}` gives another: the same for the default `zorder=0`, and under
a rectangle raised over 1.

### A mark drawn over another has its own level

No call fails, and a call that passes no `zorder` draws what it drew. Where a painter drew
one of its marks a level over another, it computed that level from `zorder`. Each now has
its own argument, whose default is the level it had:

| Painter | Argument (default) | Over |
|---|---|---|
| `histogram_panel` | `outline_zorder=2` | the fill, `zorder=1` |
| `trajectory_panel` | `marker_zorder=3`, `end_zorder=4` | the line, `zorder=2` |
| `choropleth_painter`, `raster_painter` | `boundary_zorder=3` | the fill or image, `zorder=2` |

A call that raised `zorder` passes the others as well
(`histogram_panel(ax, bins, zorder=5, outline_zorder=6)`).

Three painters draw the lower mark first at the same level instead:

- `lines_panel`: every band is drawn before the first line. With `zorder=` a band was one
  level under its line and now takes the line's level. With one `zorder` for all series
  the picture changes only where another mark sat between the two levels. With a level
  per series, a band is now over the lines of lower levels. `band_zorder=` (one value, or
  a dict by series) gives the bands levels of their own.
- `bars_panel`: the intervals are drawn after every bar. With `zorder=` they were half a
  level over the bars and now take the bars' level; `err_style={"zorder": ...}` gives
  them their own.
- `pies_panel`: the ring (first entry).

## 2026-12-10 (f677a19)

A painter does no math (ruling of 2026-12-10; `ROLES.md`, "The rule"). These entries move
what the painters still computed to helpers that the caller runs, and what two painters
still changed on the Axes to the layout. Each replacement below draws what the old call
drew (compared pixel for pixel) unless its entry says otherwise.

### `bars_panel` draws the bars it is given

Removed from the painter (a TypeError): `x=`, `x_order=`, `arrangement=`, `offset=`,
`base=`, `lo=`, `hi=`. They are the helper's, which returns each row with its bar's
`position`, `start` and `width`:

```python
from idd_figures.lib.helpers.bars import bar_positions

placed = bar_positions(df, x="country", value="value", hue="part")
cell(
    (0, 0),
    paint(bars_panel, placed, value="value", hue="part"),
    xticks=category_ticks(level_order(df["country"])),
)

placed = bar_positions(df, x="country", value="value", interval=("lo", "hi"))   # was lo=, hi=
bars_panel(ax, placed, value="value", interval=("interval_lo", "interval_hi"))
```

`bar_positions` takes `x_order`, `hue_order`, `arrangement`, `width`, `offset` and `base`
as the painter did, and raises what it raised for two rows of one bar. `by=` names the
columns of a facet's panels, so that each panel is placed by itself. `hue`, `hue_order`,
`colors`, `labels`, `horizontal` and the style options stay with the painter.

### `range_bars_panel` draws the bars and the dots where its rows say

Removed from the painter (a TypeError): `group_order=`, `pair_offset=`, `seed=`. Two
helpers give the bars and the unit dots their positions:

```python
from idd_figures.lib.helpers.bars import range_bar_positions, range_dot_positions

place = {"group_col": "location_id", "years": (2000, 2023), "group_order": ranked}
bars = range_bar_positions(stats_df, **place)
dots = range_dot_positions(values_df, **place, seed=0)
range_bars_panel(ax, bars, years=(2000, 2023), group_col="location_id", values_df=dots)
```

`pair_offset=` and `bar_width=` go to both helpers (they space the pair by the width and
give each bar the two ends of its mean tick, that wide; the painter takes no `bar_width`
since the second commit of this date, above). `group_col=` is needed by the painter only with `values_df=`. A
`group_order` that names a group without rows was an error; the group now keeps its
position and nothing is drawn there. `plot_range_bars` takes what it took and makes these
calls.

### `areas_panel` draws the bands it is given

Removed from the painter (a TypeError): `value=`. The helper stacks the series and returns
each row with its band's `bottom` and `top`:

```python
from idd_figures.lib.helpers.areas import stack_bands

bands = stack_bands(df, x="year_id", value="deaths", hue="cause")       # hue_order= as it was
cell((0, 0), paint(areas_panel, bands, x="year_id", hue="cause"))
```

The helper raises what the painter raised: a series with no row, or more than one, at an
x; a missing or negative height. `by=` names the columns of a facet's panels.

### `heatmap_panel` draws the cells it is given

Removed from the painter (a TypeError): `x_order=`, `y_order=`. A helper gives the cells
of a table their place: each cell's four edges, which the painter draws, and its centre
(`"column"` and `"row"`, which `x` and `y` name). A call that passes the table itself, with
category names in `x` and `y`, raises a ValueError. (This paragraph and the code are in the
form of the second commit of this date, above, when the edges became the helper's.) With
`fmt=`, the painter no longer chooses black or white for each text:
`text_color=` names a column of colors, which a second helper makes.

```python
from idd_figures.lib.helpers.heatmap import heatmap_cells, text_tones

cells = heatmap_cells(table, x="year", y="cause")               # x_order=, y_order= as they were
cells = text_tones(cells, value="rate", cmap="magma")           # for fmt=: the painter's cmap and norm
cell(
    (0, 0),
    paint(heatmap_panel, cells, value="rate", cmap="magma", fmt="{:.2f}", text_color="text_color"),
    xticks=category_ticks(level_order(table["year"])),
    yticks=category_ticks(level_order(table["cause"]), reverse=True),   # first row at the top
)
```

`heatmap_cells` raises what the painter raised for two rows of one cell; `by=` names the
columns of a facet's panels. Without `text_color=` the texts are `text_style`'s color, or
matplotlib's default.

### `lines_panel` and `trajectory_panel` join the rows in the order given

Removed: `lines_panel(sort=)` and `trajectory_panel(order=)` (a TypeError). A `lines_panel`
call that passed no `sort` raises nothing and changes as well: the painter sorted each
line's rows by x by default and now joins them as they come.

```python
from idd_figures.lib.helpers.order import sort_within

ordered = sort_within(df, "year_id", within="location_id")
lines_panel(ax, ordered, x="year_id", value="mid", hue="location_id")
trajectory_panel(
    ax, ordered, x="level", y="aid", group="location_id",
    end_col="year_id", end_values=(2000, 2023),             # was order="year_id", end_values=...
)
```

`trajectory_panel(end_values=)` named two values of `order`; it now goes with `end_col=`,
the column those values are in. Without them the end markers are on each path's first and
last row. `plot_lines` (its `sort=True`) and `plot_trajectory` (its `order=`) sort as
before. `facet_grid` hands each panel its rows in the frame's order: sort the frame first.

### `composition_panel` writes no text and `composition_arrows_panel` scales nothing

Removed: `composition_panel(text=, text_where=, text_style=)` (a TypeError). A text beside
points is `point_labels`, on positions that the cell computes on its ternary Axes:

```python
from idd_figures.lib.helpers.composition import ternary_xy
from idd_figures.lib.painters.annotations import point_labels

cell(
    (0, 0),
    [
        paint(composition_panel, df, components=components, color_col="value"),
        paint(point_labels, on_axes(ternary_xy, df, components=components),
              x="x", y="y", text="name"),
    ],
    projection="ternary",
)
```

`text_where` is `point_labels`' `where=`, and the keys of `text_style` are its keyword
arguments. `plot_composition` takes `text=`, `text_where=` and `text_style=` as before.

`composition_arrows_panel` scaled each end of an arrow to the Axes' `ternary_sum`. The
caller now scales first, with the helper that also gives each arrow its step (the code is
in the form of the second commit of this date, above; the painter takes no `end=`):

```python
from idd_figures.lib.helpers.composition import arrow_steps

arrows = arrow_steps(df, start, end)             # total= the Axes' ternary_sum when it is not 1
composition_arrows_panel(tax, arrows, start=start)
```

### The map painters cut nothing and leave the aspect as set

Removed: `disputed_boundary_painter(extent=)` (a TypeError). The painter draws the lines
it is given, as does `map_cell_painter(disputed_gdf=)`, which cut them to its `extent`. A
caller that paints either on a cell or an Axes of its own cuts first:

```python
from idd_figures.lib.helpers.maps import clip_to_extent

disputed_boundary_painter(ax, clip_to_extent(disputed_gdf, extent))
```

`map_cell`, `map_panel` and `map_facet` cut before they paint and draw what they drew.

The map painters no longer change the aspect of their Axes (geopandas set it from the
map's latitude), and a cell sets nothing after its painters: `Paint.aspect` is removed, and
`map_axes_calls(extent)` now sets the aspect to 1 with the extent, before painting. This
changes the picture in two places. A cell of the caller's own with
`axes=map_axes_calls(extent)` kept the aspect geopandas left and now has aspect 1, which
is what `map_cell` draws. A GeoAxes the caller made keeps the aspect it had before the
painter was called (1, unless the caller set another).

### `bin_legend_panel` draws swatches, and a color bar is the layout's

The painter takes one row per swatch and no longer lays the swatches out or draws a color
bar. Removed from it (a TypeError): `colors=`, `labels=`, `spacing=`, `margin=`,
`bin_bottom=`, `bin_top=`, `label_gap=`, and the color-bar options `mappable=`,
`use_colorbar=`, `orientation=`, `cbar_label=`, `cbar_label_fontsize=`, `ticks=`.

```python
from idd_figures.lib.helpers.legend import bin_swatches

cell((1, 0), paint(bin_legend_panel, bin_swatches(colors, labels)),
     axes=[axes_call("axis", "off")])
cell((1, 0), bin_legend_cell(colors=colors, labels=labels))      # the same, in one call
```

`bin_swatches` takes the layout options the painter took. `bin_legend_cell` takes every
option it took and draws what it drew, the color bar included
(`bin_legend_cell(mappable=mappable, use_colorbar=True)`): that form is now the layout's
color-bar slot, `colorbar(mappable, inset=(left, bottom, width, height),
bar_calls=[axes_call(...)])`, which draws the bar in that part of its cell. `map_panel` and
`map_facet` build their legends with `bin_legend_cell`.

## 2026-12-09 (f677a19)

These entries move two things out of the painters (the entries of 2026-12-10, above,
finish both). Math goes to helpers that the caller runs (`idd_figures.lib.helpers`). What a painter set on the Axes (axis labels, the names
of category ticks, a map's extent) goes to the cell, which takes it as values:
`cell(at, content, xlim=, ylim=, xticks=, yticks=, xlabel=, ylabel=, grid=,
axes=[axes_call(method, ...)])`. `facet_grid` takes the same for its panels. On an Axes
the caller made itself, the same values are set with `ax.set(...)` before the painter is
called.

### Axis labels are the cell's

Removed (a TypeError): `xlabel=` and `ylabel=` from `lines_panel`, `scatter_panel`,
`areas_panel`, `trajectory_panel`, `heatmap_panel`, `bars_panel` and `histogram_panel`;
`ylabel=` from `range_bars_panel`.

```python
cell((0, 0), paint(lines_panel, df, x="year_id", value="mid"), xlabel="Year", ylabel="Deaths")

lines_panel(ax, df, x="year_id", value="mid")        # on an Axes the caller made
ax.set(xlabel="Year", ylabel="Deaths")
```

`facet_grid` has its own `xlabel=` and `ylabel=`; a label in `panel_kwargs` is the same
TypeError. `plot_lines`, `plot_scatter`, `plot_trajectory` and `plot_range_bars` take
`xlabel=` / `ylabel=` as before.

### Category names are the cell's ticks

`bars_panel`, `range_bars_panel` and `heatmap_panel` no longer name their ticks. Category
`k` is drawn at position `k`, and the Axes shows numbers there until the names are given.
`range_bars_panel(name_col=)` is removed (a TypeError). (The code is in the form of
2026-12-10, when the positions became a helper's: see the entries above.)

```python
from idd_figures.lib.frames import level_order
from idd_figures.lib.helpers.bars import bar_positions
from idd_figures.lib.helpers.heatmap import heatmap_cells
from idd_figures.lib.helpers.ticks import category_ticks

cell(
    (0, 0),
    paint(bars_panel, bar_positions(df, x="country", value="value"), value="value"),
    xticks=category_ticks(level_order(df["country"])),     # yticks= for horizontal bars
)
cell(
    (0, 1),
    paint(heatmap_panel, heatmap_cells(table, x="year", y="cause"), value="rate"),
    xticks=category_ticks(level_order(table["year"])),
    yticks=category_ticks(level_order(table["cause"]), reverse=True),   # first row at the top
)
```

The names are listed in the order the helper places them (`x_order`, `y_order`,
`group_order`, when the call passes one). `category_ticks` passes text options on (`rotation=90, fontsize=8`). On
an Axes the caller made: `ax.set_xticks(**category_ticks(names))`. `plot_range_bars` takes
`name_col=` and names the groups as before.

### `histogram_panel` draws the bins it is given

Removed (a TypeError): `value=`, `weights=`, `bins=`, `density=`. The painter takes one row
per bin (`left`, `right`, `height`), which the helper counts:

```python
from idd_figures.lib.helpers.histogram import histogram_bins

bins = histogram_bins(df, value="x", bins=30)          # weights=, density= as they were
cell((0, 0), paint(histogram_panel, bins, color="0.4"))
```

The old painter read the x scale from the Axes; the helper is told it
(`histogram_bins(..., scale="log")`, with the cell's `xscale="log"`). `by=` counts each
group of rows with the same edges. In `pair_grid`, the binning options that were in
`histogram_kwargs` go in the new `bins_kwargs`.

### `hexbin_panel` is `hexbin_bins` and `polygons_panel`

`idd_figures.lib.painters.hexbin` is removed (an ImportError). The helper counts the
hexagons and returns their vertices; the new painter `polygons_panel` draws them.

```python
from idd_figures.lib.helpers.hexbin import hexbin_bins
from idd_figures.lib.painters.polygons import polygons_panel

hexagons = hexbin_bins(df, x="x", y="y", gridsize=40)      # extent=, mincnt= as they were
cell((0, 0), paint(polygons_panel, hexagons, x="x", y="y", polygon="bin", value="count"))
```

`cmap`, `norm`, `linewidths` and `alpha` are `polygons_panel`'s. The old painter read the
scales from the Axes; the helper is told them (`xscale="log"`, with the same scale on the
cell). Two things draw differently: a `base` declared for a log axis is kept (the old
painter put the axis back on base 10), and the automatic limits are matplotlib's margins
around the hexagons where they were the ones `Axes.hexbin` set. A caller that needs a
given frame passes `xlim` / `ylim`.

### `pies_panel` draws the wedges it is given

Removed from the painter (a TypeError): `angle=`, `radius=`, `hue_order=`, `full_value=`,
`scale=`, `start_angle=`. They are the helper's, which adds the columns the painter reads
(`start`, `end`, `sweep`, `wedge_s`; `max_radius=` is the helper's too since the second
commit of 2026-12-10, above):

```python
from idd_figures.lib.helpers.pies import pie_wedges

wedges = pie_wedges(df, x="slot", hue="part", angle="share")
cell((0, 0), paint(pies_panel, wedges, x="slot", hue="part", colors=part_colors))
```

Without `colors`, the parts take the color cycle in the order they first appear in the
rows the painter is handed (the helper returns each pie's rows in `hue_order`).

### `beeswarm_panel` is `beeswarm_positions` and `scatter_panel`

`idd_figures.lib.painters.beeswarm` is removed (an ImportError). The dots' positions and
size are computed by a helper, on the Axes once its limits are set, and the dots are drawn
by `scatter_panel`. `beeswarm_limits` moved to `idd_figures.lib.helpers.beeswarm`.

```python
from idd_figures.lib.frames import level_order
from idd_figures.lib.helpers.beeswarm import BEESWARM_DOTS, beeswarm_limits, beeswarm_positions
from idd_figures.lib.helpers.ticks import category_ticks
from idd_figures.lib.layouts.grids import cell, on_axes, paint

cell(
    (0, 0),
    paint(
        scatter_panel,
        on_axes(beeswarm_positions, df, category="group", value="value"),   # run by the cell
        hue="kind",
        colors=kind_colors,
        **BEESWARM_DOTS,
    ),
    xticks=category_ticks(level_order(df["group"])),
    **beeswarm_limits(df, category="group", value="value"),
)

# on an Axes the caller made
ax.set(**beeswarm_limits(df, category="group", value="value"))
placed = beeswarm_positions(ax, df, category="group", value="value")
scatter_panel(ax, placed, hue="kind", colors=kind_colors, **BEESWARM_DOTS)
ax.set_xticks(**category_ticks(level_order(df["group"])))
```

`beeswarm_positions` takes the painter's `category_order`, `orient`, `one_sided`,
`gap_fraction`, `margin`, `marker` and engine options, and raises the ValueError the
painter raised when a limit is still automatic. `hue`, `colors`, `color`, `marker` and
`alpha` are `scatter_panel`'s. `draw_margin=True` is two calls of `reference_lines` at the
positions `beeswarm_margins(df, category="group")` returns. A `hue` value that `colors`
lacks raised in `beeswarm_panel`; `scatter_panel` draws it in `missing_color`, and in
matplotlib's default color when that is None. `idd_beeswarm` still raises; it makes these
calls and draws what it drew.

### `scatter_panel` takes its sizes and positions as columns

Removed (a TypeError): `jitter=`, `seed=`, and `size=(column, function)`. Both are computed
before the painter is called:

```python
from idd_figures.lib.helpers.scatter import jitter
from idd_figures.lib.style import size_by_logpop

sized = df.assign(dot=size_by_logpop(df["population"]))    # was size=("population", size_by_logpop)
moved = jitter(sized, {"slot": 0.2}, seed=0)               # was jitter=0.2 with x="slot"
scatter_panel(ax, moved, x="slot", y="value", size="dot")
```

`jitter=(0.2, 0.1)` is `{"slot": 0.2, "value": 0.1}`; with the same seed the draw is the
one the painter made. `plot_scatter` passes its options on, so the same applies to it.

### `basemap_painter` sets no extent and no background

Removed: `basemap_painter(extent=)` (a TypeError). `basemap_painter` and `map_cell_painter`
no longer call `set_extent` or set the Axes' face color for `ocean="fill"`; the GeoAxes
has its extent when they are called. `map_cell`, `map_panel` and `map_facet` have their
cell set both and draw what they drew. A caller that paints a map painter on a cell or an
Axes of its own:

```python
from idd_figures.lib.layouts.maps import map_axes_calls

cell(
    (0, 0),
    paint(map_cell_painter, None, extent=extent, gdf=gdf, value_col="value", ocean="fill"),
    projection=ccrs.PlateCarree(),
    axes=map_axes_calls(extent, ocean="fill"),
)

ax.set_extent(extent, crs=ccrs.PlateCarree())        # on a GeoAxes the caller made
basemap_painter(ax, ocean=True)
```

Since 2026-12-10 `map_axes_calls` sets the aspect as well and the map painters leave it
as set (see that day's entry on the map painters).

### `composition_panel` and `composition_arrows_panel` name no corners

Removed: `labels=` (a TypeError). The names of the three corners are the cell's:

```python
import mpltern  # registers the "ternary" projection

from idd_figures.lib.layouts.composition import corner_labels

cell(
    (0, 0),
    paint(composition_panel, df, components=components, color_col="value"),
    projection="ternary",
    axes=corner_labels("Health", "Education", "Income"),     # top, left, right
)
```

A `composition_panel` call that passed no `labels` had the corners named after the columns
and now has them unnamed. `plot_composition` takes `labels=` and names them after the
columns by default, as before.

### `bin_legend_panel` leaves its Axes as it finds it

The painter no longer turns the Axes' frame and ticks off or sets its limits. A cell whose
content is `paint(bin_legend_panel, ...)` shows a frame and ticks until the cell is told to
drop them (the code is in the form of 2026-12-10, when the swatches became rows: see that
day's entry):

```python
cell((1, 0), paint(bin_legend_panel, bin_swatches(colors, labels)),
     axes=[axes_call("axis", "off")])
cell((1, 0), bin_legend_cell(colors=colors, labels=labels))      # the same, in one call
```

`bin_legend_cell` is in `idd_figures.lib.layouts.grids`. On an Axes the caller made:
`ax.axis("off")` before the painter.

## 2026-12-08

### `beeswarm_panel` sets no limits (f50d1de)

Removed from the painter: `value_lim`, `value_stretch`, `edge_pad` (a TypeError). An Axes
whose x or y limits are still automatic raises a ValueError: the dots are sized in pixels
against the limits, so both are set before the painter is called.

`beeswarm_limits` takes `value_lim`, `value_stretch` (0.2) and `edge_pad` (0.5) with the
defaults the painter had, and `category_order`, `orient`, `one_sided` and `margin`, which
are given the same values as in the positions call. Any other limits work. The painter
itself was removed on 2026-12-09: that entry (above) shows the whole call, with the limits
as the cell's values (`**beeswarm_limits(...)`) or `ax.set(**beeswarm_limits(...))`.

### `scatter_panel` draws the dots only (d104bd8)

Removed: `shade=` and `ref_lines=` (a TypeError). The shaded rectangle is the new annotation
painter `shaded_region`, whose arguments are the keys the `shade` dict had; a reference
line is `reference_lines`.

```python
from idd_figures.lib.painters.annotations import reference_lines, shaded_region

shaded_region(ax, x=(None, 0.5), y=(None, 0.5), text="low, low", anchor="lower left")
scatter_panel(ax, df, x="x", y="y")
reference_lines(ax, h=[0.5])
reference_lines(ax, v=[0.5], alpha=0.5)   # the old painter drew its vertical lines at half opacity
```

In a grid the three are the cell's list: `cell(at, [paint(shaded_region, None, ...),
paint(scatter_panel, df, ...), paint(reference_lines, None, ...)])`. `plot_scatter` keeps
`shade=` and `ref_lines=`.

### `composition_panel` draws the three columns as given and sets no grid (6ae2da3)

Removed: `normalize=` and `gridlines=` (a TypeError). Nothing replaces `normalize`: the
ternary Axes places a row by its shares of the row's sum, so the picture was the same with
and without the division. A caller that drew with the painter directly and wants the grid
it set:

```python
tax.grid(visible=True, linewidth=0.4)
```

`plot_composition` takes `gridlines=` (default True) and draws that grid.

### `lines_panel` draws the values as given and sets no margin (456d804)

Removed: `value_scale=`, `anchor=`, `x_margin=` (a TypeError). A call that passed none of
them changes as well: the painter set a 1% x margin by default and no longer does, so the
Axes keeps matplotlib's 5% until the caller sets it.

```python
from idd_figures.lib.numbers import shared_scale
from idd_figures.lib.painters.annotations import reference_lines

multiplier, suffix = shared_scale(df[["mid", "lo", "hi"]])      # was value_scale="auto"
in_units = df.assign(**{c: df[c] * multiplier for c in ("mid", "lo", "hi")})
lines_panel(ax, in_units, x="year_id", value="mid", lo="lo", hi="hi")
reference_lines(ax, v=2023, color="grey", linestyle=":", linewidth=0.8, zorder=2)  # was anchor=2023
ax.set_ylabel("Deaths" + suffix)
ax.margins(x=0.01)                                              # was the default x_margin
```

`resolve_scale(setting, values)` still turns a `value_scale` setting (`"auto"`, a number, a
`(multiplier, suffix)` pair) into the pair. In a grid the line is a second painter call in
the cell's list (`paint(reference_lines, None, v=2023, ...)`) and the margin and the label
are the cell's values (`ylabel="Deaths" + suffix, axes=[axes_call("margins", x=0.01)]`).
`plot_lines` takes `x_margin` (default 0.01).

### `range_bars_panel` has no relative form and sets no limit, scale or tick style (650e667)

Removed: `relative=` (a TypeError). The painter no longer divides by the group's mean, sets
a log2 y scale with limits 0.25 to 4 and a line at 1, starts the absolute y-axis at 0, trims
the x-axis, or turns the group names upright at 8 points. It draws the values it is given
(and, since 2026-12-09, does not name its group ticks: see above).
`exemplar_range_bars_two_panel` (`lib/examples.py`) does each of these as a caller, with
the cell's values, and draws the picture the painter drew (the code is in the form of
2026-12-10, when the positions became two helpers': see that day's entry):

```python
statistics = ["lo", "hi", "med", "mean"]
over_mean = stats_df.assign(**{s: stats_df[s] / stats_df["mean"] for s in statistics})
names = category_ticks(group_names, rotation=90, fontsize=8)      # in the order drawn
place = {"group_col": group_col, "years": years, "group_order": group_order}
cell(
    (0, 0),
    paint(
        range_bars_panel,
        range_bar_positions(stats_df, **place),
        values_df=range_dot_positions(values_df, **place),
        **options,
    ),
    name="abs",
    xlim=(-0.7, n_groups - 0.3),
    ylim={"bottom": 0},
    xticks=names,
)
cell(
    (1, 0),
    [
        paint(range_bars_panel, range_bar_positions(over_mean, **place), **options),
        paint(reference_lines, None, h=1, color="k", zorder=2),
    ],
    name="rel",
    sharex="abs",
    yscale={"value": "log", "base": 2},
    ylim=(0.25, 4),
    ylabel="relative to group mean",
    xticks=names,
)
```

One edge differs: a group whose mean is exactly 0 was drawn undivided by the old painter;
the division now gives no finite value and nothing is drawn for it.

### `range_bars_panel` ranks nothing (2161147)

The painter sorted its groups by the median of the second year. The groups now run where
they first appear in the rows of `stats_df`, or in `group_order`. For the old picture
(since 2026-12-10 the order is given to the helper that places the bars):

```python
ranked = stats_df[stats_df["year_id"] == end_year].sort_values("med")[group_col]
bars = range_bar_positions(stats_df, group_col=group_col, years=years, group_order=ranked.tolist())
range_bars_panel(ax, bars, years=years)
```

### One default order: the rows' (aec5a1a)

A painter or layout given no order takes its series, groups, categories and facets where
they first appear in the rows. `hue_order` (lines, bars, areas, pies, scatter; for the
stacks of bars and areas since 2026-12-10 an argument of `bar_positions` and `stack_bands`),
`row_order` / `col_order` (`facet_grid`) and the paths of `trajectory_panel` and
`trajectory_explorer` used to fall back to the sorted values. For a call that passed no
order this can change the legend order, the stacking order of bars and areas, the wedge
order of pies, which mark is drawn over which, where each facet sits, and the colors
matplotlib's cycle assigns. To keep a figure as it was, sort the frame or pass the order
(`hue_order=sorted(df[hue].unique())`).

`trajectory_panel` and `trajectory_explorer` take `group_order`. The beeswarm's `order=`
is `category_order=` (since 2026-12-09 an argument of `beeswarm_limits`,
`beeswarm_positions` and `beeswarm_margins`).
