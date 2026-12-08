# Changes a consumer has to act on

A consumer pins idd-figures by commit. This file lists, newest first, each commit after
50470f9 (2026-10-18) that makes an existing call fail or draw something else, with what the
caller writes instead. Additions (new painters, layouts and options) are not listed: the
commits of 2026-12-07 added many and left default calls drawing what they drew before
(compared pixel for pixel at the time); `integrations/idd-lsae-hdi/ledger.md` names them.

Every entry below applies one division of work (rulings of 2026-12-07 and 2026-12-08):

- A **painter** is handed an Axes and draws marks on it. It computes no statistic, and sets
  no scale, limit, margin, grid or tick style.
- The **layout** makes the Axes: position, size, projection, sharing, title, scale
  (`cell(..., yscale="log")`).
- The **caller** (a figure function) prepares the values, sets limits, margins and tick
  style on the Axes, and saves.

A second mark on the same Axes (a reference line, a shaded region) is a second painter
call. In a grid, several painter calls in one cell are the layers of `layers_panel`:
`paint(layers_panel, df, layers=[(painter, options), (painter, options, other_data), ...])`.

The standalone figure functions (`plot_lines`, `plot_scatter`, `plot_composition`,
`idd_beeswarm`) make these calls themselves and draw what they drew before. A consumer that
calls only those changes nothing, except for the default order (last entry).

## 2026-12-08

### `beeswarm_panel` sets no limits (f50d1de)

Removed from the painter: `value_lim`, `value_stretch`, `edge_pad` (a TypeError). An Axes
whose x or y limits are still automatic raises a ValueError: the dots are sized in pixels
against the limits, so both are set before the painter is called.

```python
from idd_figures.lib.painters.beeswarm import beeswarm_limits, beeswarm_panel

ax.set(**beeswarm_limits(df, category="group", value="value"))   # the limits it used to set
beeswarm_panel(ax, df, category="group", value="value")
```

`beeswarm_limits` takes `value_lim`, `value_stretch` (0.2) and `edge_pad` (0.5) with the
defaults the painter had, and `category_order`, `orient`, `one_sided` and `margin`, which
are given the same values as in the painter call. Any other limits work: `ax.set(xlim=...,
ylim=...)`. In a grid, the cell's content is a function that does both steps:

```python
def swarm(ax, df, **options):
    ax.set(**beeswarm_limits(df, category=options["category"], value=options["value"]))
    return beeswarm_panel(ax, df, **options)

cell((0, 0), paint(swarm, df, category="group", value="value"))
```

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

In a grid: `layers=[(shaded_region, {...}), (scatter_panel, {...}), (reference_lines,
{...})]`. `plot_scatter` keeps `shade=` and `ref_lines=`.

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
lines_panel(ax, in_units, x="year_id", value="mid", lo="lo", hi="hi", ylabel="Deaths" + suffix)
reference_lines(ax, v=2023, color="grey", linestyle=":", linewidth=0.8, zorder=2)  # was anchor=2023
ax.margins(x=0.01)                                              # was the default x_margin
```

`resolve_scale(setting, values)` still turns a `value_scale` setting (`"auto"`, a number, a
`(multiplier, suffix)` pair) into the pair. In a grid the line is a layer
(`layers=[(lines_panel, {...}), (reference_lines, {"v": 2023, ...})]`) and the margin is
set on each Axes after the grid is built. `plot_lines` takes `x_margin` (default 0.01).

### `range_bars_panel` has no relative form and sets no limit, scale or tick style (650e667)

Removed: `relative=` (a TypeError). The painter no longer divides by the group's mean, sets
a log2 y scale with limits 0.25 to 4 and a line at 1, starts the absolute y-axis at 0, trims
the x-axis, or turns the group names upright at 8 points. It draws the values it is given
and names its group ticks. `exemplar_range_bars_two_panel` (`lib/examples.py`) does each of
these as a caller and draws the picture the painter drew:

```python
statistics = ["lo", "hi", "med", "mean"]
over_mean = stats_df.assign(**{s: stats_df[s] / stats_df["mean"] for s in statistics})
relative = [
    (range_bars_panel, {**options, "ylabel": "relative to group mean"}),
    (reference_lines, {"h": 1, "color": "k", "zorder": 2}),
]
cell((1, 0), paint(layers_panel, over_mean, layers=relative), name="rel",
     yscale={"value": "log", "base": 2})
# after the grid is built
below.set_ylim(0.25, 4)
absolute.set_ylim(0, None)
absolute.set_xlim(-0.7, n_groups - 0.3)
plt.setp(ax.get_xticklabels(), rotation=90, fontsize=8)
```

One edge differs: a group whose mean is exactly 0 was drawn undivided by the old painter;
the division now gives no finite value and nothing is drawn for it.

### `range_bars_panel` ranks nothing (2161147)

The painter sorted its groups by the median of the second year. The groups now run where
they first appear in the rows of `stats_df`, or in `group_order` (a listed group with no
rows is an error). For the old picture:

```python
ranked = stats_df[stats_df["year_id"] == end_year].sort_values("med")[group_col]
range_bars_panel(ax, stats_df, group_col=group_col, years=years, group_order=ranked.tolist())
```

### One default order: the rows' (aec5a1a)

A painter or layout given no order takes its series, groups, categories and facets where
they first appear in the rows. `hue_order` (lines, bars, areas, pies, scatter),
`row_order` / `col_order` (`facet_grid`) and the paths of `trajectory_panel` and
`trajectory_explorer` used to fall back to the sorted values. For a call that passed no
order this can change the legend order, the stacking order of bars and areas, the wedge
order of pies, which mark is drawn over which, where each facet sits, and the colors
matplotlib's cycle assigns. To keep a figure as it was, sort the frame or pass the order
(`hue_order=sorted(df[hue].unique())`).

`trajectory_panel` and `trajectory_explorer` take `group_order`. `beeswarm_panel(order=)`
is `category_order=`.
