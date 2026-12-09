---
kind: ledger
repo: idd-lsae-hdi
date: 2026-12-07
phase: round 2 (non-map figures) — survey result and dispositions
gate: none before the build (Bobby approved the full sequence 2026-12-07 and stepped away);
  every disposition marked "Claude's call" is his to overrule on return
feeds: the port of idd-lsae-hdi's figure functions, done by the idd-figures session under
  Bobby's blanket of 2026-12-07 (port_log.md). handoff_round2.md was never delivered
---

# Ledger: what idd-lsae-hdi's figure code calls that idd-figures did not have

## How this was made

The two inbox notes of 2026-12-07 are not the specification. The specification is what
idd-lsae-hdi's figure functions call. Their working tree (source files dated 2026-12-03,
uncommitted, locked on idd-figures 50470f9) was parsed, not run: every call from
`src/idd_lsae_hdi/lib/figures/*.py` and `lib/figures/layouts/grids.py` into their local
`lib/figures/painters/` package, with the keyword arguments each call passes, including the
ones passed through module-level style dicts. Their local painters were read in full.

Rulings this ledger works under (`.claude/DECISIONS.md`, 2026-12-07): idd-figures must be
able to make all their figures with its own approaches; where the difference is that they
break a written standard, they change; the plotly explorer is in scope; no new painter that
is one nuance away from an existing painter.

Dispositions: **option** (added to an existing painter, defaults preserved); **painter**
(new, with the reason it is not an option); **compose** (two or three calls of existing
painters; no new painter); **helper** (a function that is not a painter); **they change**
(with the rule or the reason); **stays theirs**.

## 1. Options on existing painters

| Painter | Added | Replaces in their tree |
|---|---|---|
| `lines_panel` | `sort` (False keeps the rows' order), `drawstyle` (per series; the band steps with it), `zorder` (per series); `color_col` + `cmap` + `norm` + `color_by` ("series" or "segment"). Removed 2026-12-08 (456d804): `value_scale`, `anchor` and the x margin with its `x_margin` option, which are the caller's | their rewrite of `lines_panel`; `value_lines_panel` |
| `scatter_panel` | `color_col` + `cmap` + `norm`; `hue_order`; `missing_color`; `rasterized`; `jitter` + `seed`. Not options: an interval per row, a text beside points, a shaded rectangle and reference lines are separate calls (section 4). The painter's own `shade` and `ref_lines` went on 2026-12-08 (d104bd8): the shade is `shaded_region`, which has the `None` side, the `anchor` corner and the `text_style` added here | their wrapper; `dot_interval_panel`, `dumbbell_panel`, `strip_panel` (see section 3) |
| `trajectory_panel` | `alpha`; `marker_s=None`; `marker_where`; `end_values`; `end_hollow`; `labels`. Intervals and text are separate calls (section 4); both take `hue` and a color per group, so they follow the paths' colors | their rewrite |
| `range_bars_panel` | `pair_col` (the two-level column; was fixed to `year_id`), `bar_lw`, `mean_lw`, `med_s`, `dot_s`, `dot_alpha`, `pair_offset`, `name_col`, `ylabel` | their rewrite |
| `composition_panel` | `norm`; `edgecolors`, `linewidths`, `marker`; `text` / `text_where` / `text_style` (an argument here because the label's place is the painter's projection of the shares); `unit_triangle` (outline of the shares between 0 and 1, for widened limits) | their wrapper's edge, cross and text branches; `triangle_frame` |
| `plot_composition` | `ternary_lim` (widen the limits so rows with a negative share are drawn) | `composition_panel(negatives="keep")` on a plain Axes |
| `choropleth_painter`, `map_cell_painter`, `map_panel`, `map_facet` | `missing_style` (color, hatch, edgecolor, linewidth) beside `missing_color` | `missing_hatch_painter` |
| `bin_legend_panel` | accepts the data argument a grid cell passes | their wrapper |
| `map_facet`, `map_panel` | `preview=True` keeps `ocean="fill"` (offline-safe); only the Natural Earth layers are skipped | `ocean_fill` |

`pair_col` also answers gap 1 of idd-forecast-mbp's note (2026-08-24); `zorder` answers
item 9b of idd-forecast-malaria's note (2026-09-04), and its item 9c (a way to suppress the
painter's x margin) is answered by the painter setting none since 456d804.

Every default call draws what it drew at 50470f9 (rendered and compared pixel for pixel:
`scatter_panel`, `lines_panel`, `trajectory_panel`, `range_bars_panel`,
`composition_panel`), with three exceptions that were defects here:
`composition_panel(gridlines=False)` turned the grid off (it never did; since 6ae2da3 the
painter sets no grid and the option is `plot_composition`'s);
`range_bars_panel` no longer raises for a frame without a `group_name` column; and the
beeswarm aligns placed points by position, so a frame whose index is not 0..n-1 is drawn
(it used to lose its dots in an index join).

Not added: a uniform `color` for `composition_panel` (the ledger's first draft listed it;
none of their calls needs it once the edge layer is a second call with `edgecolors`).

## 2. New painters, and why each is not an option on an existing one

| Painter | Mark | Why not an option |
|---|---|---|
| `histogram_panel` (`painters/histogram.py`) | binned counts of one sample, optionally weighted; filled, outlined or both | no existing painter bins |
| `bars_panel` (`painters/bars.py`) | one bar per row of a tidy frame (`x`, `value`, `hue`); `arrangement="stacked"` or `"grouped"`; upright or horizontal; `base` column; `lo` / `hi` intervals; value labels; `width` / `offset` within the slot | no bar-from-a-base mark existed (`range_bars_panel` draws a lo-to-hi line with a median and a mean per snapshot); stacked and grouped are one painter because only the bars' positions differ |
| `areas_panel` (`painters/areas.py`) | bands stacked over an ordered x from a tidy frame, colored per band, or by a value per band or per segment | a filled, stacked band is a different mark from a line; one painter covers their `stacked_area_panel` and `value_areas_panel` |
| `pies_panel` (`painters/pies.py`) | one pie per position, sized in points; an `angle` column and a `radius` column | no existing painter draws wedges |
| `heatmap_panel` (`painters/heatmap.py`) | a table of values as colored cells, with the value optionally written in | no existing painter draws a table of cells |
| `hexbin_panel` (`painters/hexbin.py`) | hexagonal bins colored by the number of rows in each | a binned mark, not a point per row |
| `composition_arrows_panel` (`painters/composition.py`) | one arrow per row between two share points on the ternary Axes | two points per row and an arrow mark; `composition_panel` draws one point per row |
| `beeswarm_panel` (`painters/beeswarm.py`) | the existing beeswarm under the painter contract | not new drawing: `idd_beeswarm` now calls it, so there is one implementation |

A waterfall is not in this table: it is `bars_panel` with a `base` column (section 3). The
first draft of this ledger gave it a painter of its own; the difference from a bar chart is
where each bar starts and what its color encodes, which is an option and a `hue`.

All of these take a tidy frame, as `lines_panel` does. Their local painters take wide
frames (one column per part); the figure function melts (section 7).

## 3. Composed from existing painters (no new painter)

A panel that needs more than one painter call is one `layers_panel` cell
(`lib/painters/layers.py`): `paint(layers_panel, df, layers=[(painter, kwargs), ...])`, each
layer optionally with its own frame or a function of the cell's frame. The composition is
configuration in the figure function; no painter is written for it. A consumer that draws
the same composition often may wrap it in a local function made of these calls (Bobby,
2026-12-07: "They or us can ALWAYS make a wrapper if we are going to do a thing a lot");
such a function has no drawing code of its own. A categorical axis is
`colors.category_codes(values, order)` for the positions plus `ax.set_yticks` /
`ax.set_xticks` for the names.

| Their local painter | Drawn here as |
|---|---|
| `dot_interval_panel` | `interval_bars`, then `scatter_panel`; a hollow dot is `color="white"` with `edgecolors`, selected with `frames.flagged` as a second layer |
| `dumbbell_panel` | `interval_bars` between the two ends (in either order), then two `scatter_panel` layers (start, end) |
| `strip_panel` | `scatter_panel` with `jitter`; the center mark is a second layer with `marker="_"` on the per-category frame the figure function computes |
| `stacked_area_panel` | `areas_panel` with `colors` |
| `value_areas_panel` | `areas_panel` with `color_col` and `color_by="segment"` (`per_segment=False` is `color_by="series"`, which needs one value per band) |
| `stacked_bars_panel` | `bars_panel` (the default arrangement); a stack per group inside each slot is one call per group with a narrower `width` and an `offset`, as theirs does it |
| `grouped_bars_panel` | `bars_panel(arrangement="grouped")`; `value_fmt` as theirs |
| `waterfall_panel` | `bars_panel` with `base` = the running sum of the values before each row and `hue` = the sign (`colors` by sign); the total is one more row that starts at zero. Three lines in the figure function; the test `test_a_waterfall_is_bars_with_a_base_column` shows them |
| `pie_row_panel` | `pies_panel` on the pies' codes: `shares` -> the `angle` column; `equal_angles` -> `angle=None`; `radius` -> the `radius` column (a value per pie); `part_radius` -> `radius` = the value column; `area` -> `scale="area"`; `ring` / `ring_fill` -> `ring=True` or `ring={"facecolor": ...}`; the names under the pies are `ax.set_xticks` |
| `value_lines_panel` | `lines_panel` with `color_col` |
| `category_legend_panel` | the grid's `legend(...)` cell with `style.legend_handles` |

## 4. Helpers and annotation painters

| Name | Where | What |
|---|---|---|
| `reference_lines` | `lib/painters/annotations.py` | horizontal, vertical, identity and sloped lines in one style per call |
| `point_labels` | same | a text beside each chosen row's point, fixed offset in points; with `hue`, a color per group |
| `corner_text` | same | a note in a named corner of the axes |
| `shaded_region` | same | a shaded rectangle under the marks, a side of which may run to the axes' edge, with an optional text in the middle or in a named corner (d104bd8; it was `scatter_panel(shade=)`) |
| `axes_legend` | same | a legend inside the axes; `loc` is required and `"best"` is refused |
| `interval_bars` | same | a segment per row between two interval-end columns, horizontal or vertical, with optional caps (`capsize`); with `hue`, a color per group; what `bars_panel` calls for its intervals |
| `layers_panel` | `lib/painters/layers.py` | several painter calls on one Axes as one grid cell (section 3) |
| `legend_handles` | `lib/style.py` | `(handles, labels)` of patch, line or marker handles from a label-to-color mapping |
| `categorical_scale` | `lib/colors.py` | `(cmap, norm, colors)` for an ordered list of categories, the same triple `binned_colormap` returns, for `choropleth_painter` and the bin legend |
| `category_codes` | same | each value's position in the ordered list (NaN for missing, an error for a value not listed); the code column `categorical_scale` colors, and the positions of a categorical axis |
| `flagged` | `lib/frames.py` | the rows where a boolean column is true (missing counts as false) |
| `beeswarm_limits` | `lib/painters/beeswarm.py` | the x and y limits a beeswarm of a frame is usually placed in, as a dict for `ax.set`; the caller applies them before `beeswarm_panel`, which sets none (f50d1de) |
| `per_series` | `lib/style.py` | one style value, or a dict of them keyed by hue value (what `lines_panel` did privately; now shared with `bars_panel` and `areas_panel`) |

The four annotation painters that need no frame (`reference_lines`, `corner_text`,
`shaded_region`, `axes_legend`) take `(ax, _data=None, ...)`, so each is also a grid cell's painter or a
layer.

`point_labels` uses a fixed offset. The association-aware placement idd-tc-mortality asked
for (2026-07-22) is not built; when it is, it becomes a placement strategy of this function.
(Claude's call.)

## 5. Layout

Their `lib/figures/layouts/grids.py` (`facets`, `scatter_matrix`, `stacked`, `titled`,
`inch_margins`, `colorbar_column`). Its stated gaps in our `facet_grid` were accurate: facet
values were sorted, sharing was all panels or none, and there was no legend, color-bar or
title cell. All in `lib/layouts/grids.py` now:

| Theirs | Here | Differences to carry over |
|---|---|---|
| `facets` | `facet_grid` with `row_order` / `col_order`, `sharex` / `sharey` = `"row"` or `"col"`, `tick_labels="outer"`, `xscale` / `yscale`, `xlabel` / `ylabel` (outer panels only), `panel=(w, h)` inches, `margins_in`, and the bands `title`, `legend`, `colorbar` with `title_h`, `legend_h`, `colorbar_w`, `panel_title_h` | the default order is sorted, so pass the order; `titles=True` for the joined values (None is no titles); panels are named `"{i}_{j}"`, not `"panel:{i}_{j}"`; `legend_handles=` is `legend=`; `mappable=` + `colorbar_label=` is `colorbar=colorbar(mappable, label=...)`; hidden inner tick labels are opt-in (`tick_labels="outer"`) |
| `facets` with neither `col` nor `row` (one panel under a legend row) | `banded_grid(paint(...), body_size=..., legend=...)` | |
| `facets(legend_handles="panels")` | their layout wrapper offers it as `legend="panels"` (their 74b3020, 2026-12-08): 11 notebook calls use it, and an explicit palette pair would list groups that are not drawn. The figure is built twice, the first time to read the panels' labeled marks. idd-figures' own `facet_grid` takes a `(handles, labels)` pair only | |
| A log axis on one panel of a facet grid (their scatter type's per-panel `logx`) | `facet_grid(xscale=..., yscale=...)` takes a function of the panel that returns that panel's scale, None for linear (abeae4c); their `facets` passes it on (their 62774da) | |
| `scatter_matrix` | `pair_grid` | the scatters of a row share y here (theirs hid the inner tick labels of axes that were not linked) |
| `titled` | `banded_grid(body, body_size=..., title=...)` | takes the body's size, not the figure's |
| `stacked` | `inch_grid(heights, widths, cells)` | rows and columns in inches; an empty band is a row with no cell |
| `inch_margins` | `margins_in=` on `inch_grid`, `banded_grid`, `facet_grid`, `pair_grid` | |
| `colorbar_column` | `banded_grid(colorbar=...)`, or `inset(colorbar(...), left=..., right=..., bottom=..., top=...)` in a cell of their own grid | |

`grid_span(n, size, space)` gives the inches a nested grid needs for `n` panels of a size.
Legend and color-bar cells are drawn after every painter of the tree, so a bar built on a
norm that a painter scales (a hexbin's counts) is right whatever the order of the cells.

What is not carried over is the measuring (section 7): `_fit_to_content`, `_legend_rows`
and `_clear_title` grow the figure by what was drawn. Here every band has a declared size:
`legend_h` for a legend of several lines, `panel_title_h` (or `headroom`) for what panels
draw above their Axes, `margins_in` for tick labels turned on their side.

## 6. Plotly

Their `lib/figures/aid_explorer.py` (178 lines, read in full; called by
`scicomm/artifacts/aid_explorer/build.py`): a plotly Figure of one faint path per unit with
one highlight trace that a script fills on hover, and a writer for the HTML page. In scope
by Bobby's ruling. Here it is `lib/interactive/trajectory.py`, behind the optional
`interactive` extra (`plotly>=6`; imported inside the function). It is not a painter: there
is no Axes, so the function builds the Figure and returns it. Like a painter it writes
nothing.

| Theirs | Here | Differences to carry over |
|---|---|---|
| `plot_aid_explorer(frame, x=, y=, unit_col=, label_col=, year_col=, hover=, x_name=, y_name=, xlabel=, ylabel=, color=, highlight=, size=, title=)` | `trajectory_explorer(df, x=, y=, order=, group=, labels=, hover=, x_name=, y_name=, order_name=, fmt=, decimals=, color=, highlight=, lw=, marker_size=, alpha=, highlight_lw=, highlight_marker_size=, xlabel=, ylabel=, title=, size=, template=)` | no default names a quantity: `x`, `y`, `order` and `group` are required, and axis titles, tooltip names and hover columns appear only when passed. A path's name comes from `labels` (a dict from group to name, as in `trajectory_panel`), not from a name column. Nothing is rounded unless `decimals` says so (theirs rounded x to 4 places, y to 5 and the hover columns to 3). `fmt` is the tooltip's number format (theirs: `.3f`, the default here) |
| `hover_template` | private (`_hover_template`); the tooltip is set by `x_name`, `y_name`, `order_name`, `hover` and `fmt` | the same four lines as theirs |
| `POST_SCRIPT` | `HOVER_SCRIPT` | the same mechanism: the last trace is the highlight, filled from the hovered trace's own x and y, emptied on leaving |
| `GREY`, `HIGHLIGHT` | the defaults of `color` and `highlight` | |
| `HOVER_COLUMNS` | none: `hover` has no default | their three columns are theirs to pass |
| `write_aid_explorer(fig, path, embed_js=)` | not built | stays theirs for now, with `post_script=HOVER_SCRIPT`. What a page writer here takes waits for Bobby: the plan he approved said its interface depends on what the artifact-based work needs of it |

Verified here: the unit tests at plotly 7.2.0 (the lock) and at 6.0.0 (the floor), and the
script in headless Chromium at both versions. A mouse move over a path fills the highlight
trace with that path's points, leaving empties it, and the same page exported without the
script highlights nothing. A page with plotly.js embedded is 4.9 MB.

Their module docstring gives reasons for three choices: restyling every trace on hover made
the page unusable, `scattergl` shows nothing without WebGL, and rounding keeps the payload
small. None of the three was tested here. One highlight trace and `go.Scatter` are kept
because they are what their working page does; rounding is `decimals`, off by default.

## 7. They change

| What | Where in their tree | Why |
|---|---|---|
| Color bars drawn with `fig.colorbar(..., ax=ax)` (with or without `shrink=`, `pad=`) | `lib/figures/composition.py`, `levels.py` (two), `scatter.py`, `loss.py` | DECISIONS 2026-08-02: no space-stealing color bars; a bar is a grid cell (`colorbar(mappable)` or `bin_legend_panel`) |
| A legend drawn with no `loc` (matplotlib's `"best"`) | their `axes_legend` with `legend=True`; `lib/figures/scatter.py` | DECISIONS 2026-08-02 names `loc="best"`; pass an explicit `loc` (`axes_legend` here requires one). Confirmed by Bobby, 2026-12-07 |
| Mappable read from `ax.collections[-1]` / `ax.images[-1]` | figure functions listed above | not a written rule; the index depends on draw order. Pass `norm` and build `ScalarMappable(norm, cmap)` from the same two objects |
| `legend=` and `ref_lines=` passed into painters | most of their local painters | a legend and reference lines are separate calls on the same Axes (`axes_legend` with a named `loc`, `reference_lines`); in a grid, layers of a `layers_panel` cell. `scatter_panel` kept the `ref_lines` it had at 50470f9 (`h` and `v` only) until d104bd8 removed it; `plot_scatter` takes it. Bobby's ruling, 2026-12-07; the rewriting this asks of them is not a consideration |
| A text beside points and interval segments passed into painters | their `scatter_panel` and `trajectory_panel` (`text`, `text_where`, `xerr`, `yerr`) | separate calls on the same Axes: `point_labels`, `interval_bars` (layers of a `layers_panel` cell in a grid). Two painters keep theirs, each for a stated reason: `bars_panel` (`lo` / `hi`, `value_fmt`: only the painter knows where a stacked bar ends) and `composition_panel` (`text`: the label's place is the painter's projection of the shares). Bobby, 2026-12-07 |
| Tick-label rotation and font size as painter options | their bars and dots painters (`tick_rotation`, `tick_fontsize`) | a painter that assigns the category slots names them and nothing more; the figure function styles the ticks on the Axes (`plt.setp(ax.get_xticklabels(), rotation=45, ha="right")`). Bobby's ruling, 2026-12-07 |
| Axis limits and margins set by painters | `stacked_area_panel` (`ax.margins(x=0)`, `set_ylim(0, 1)`), `value_areas_panel` and `histogram_panel` (`set_xlim`), the heatmap | the figure function sets them on the Axes. `heatmap_panel` here draws the first row at the highest y instead of turning the axis over, and leaves the limits to the mesh |
| `logx=`, `logy=` passed into painters | most of their local painters, through `finish_axes` | the scale belongs to the cell: `cell(..., xscale="log")`, `facet_grid(xscale=...)`, or `ax.set_xscale` by whoever makes the Axes, before the painter is called. A painter never sets it; `histogram_panel` and `hexbin_panel` read it and bin evenly in log space. Bobby's ruling, 2026-12-07 |
| The median line of a histogram | `histogram_panel(median=True)` | the painter computes no statistic; which weighted median is drawn is a method choice that belongs to the caller. Compute it and pass it to `reference_lines(v=[...])` |
| The clip note of a histogram | `histogram_panel(clip_note=True)` | count the values outside the edges in the figure function and write them with `corner_text` in a named corner |
| Wide frames (one column per part) for bars, areas and pies; a matrix for the heatmap | `stacked_bars_panel(parts=...)`, `grouped_bars_panel(series=...)`, `stacked_area_panel(parts=...)`, `pie_row_panel(parts=...)`, `heatmap_panel(df)` | the painters here are tidy (`x`, `value`, `hue`; `x`, `y`, `value` for the heatmap), as `lines_panel` is; melt the frame (their heatmap wrapper already accepts the long form) |
| Shares normalized inside the painter | `stacked_area_panel(normalize=True)` | `areas_panel` stacks what it is given; the division by the row sum is the figure function's |
| Pies sized by slot | `pie_row_panel` (radius in slots, `set_aspect("equal")`) | `pies_panel` sizes pies in points at data positions, as `scatter_panel` sizes markers, so no aspect is set; `max_radius` is in points |
| The heatmap as an image | `heatmap_panel` (`imshow`, which sets the aspect to equal; the bar read from `ax.images[-1]`; text white above the midpoint of the range) | `heatmap_panel` here is a `pcolormesh` on the cell's own shape, colored through `norm`; the text is black or white by the cell's luminance, which also holds on a diverging map where both ends are dark |
| Log counts as a flag | `hexbin_panel(log_counts=True)` | `norm=LogNorm()`; the same norm object builds the color bar |
| A waterfall total found by its label | `waterfall_panel(total_label=...)` takes a row with that label as the total | the frame says where every bar starts (`base`); the total is a row like the others |
| y ticks hidden by the painter | `histogram_panel(hide_y=True)` | `ax.set_yticks([])` in the figure function (their `spec_histograms` already does this) |
| The triangle with negative shares on a plain Axes with a hand-drawn frame | `composition_panel(negatives="keep")`, `triangle_frame`, `project_shares` | the ternary Axes draws those rows once the limits are widened (`plot_composition(ternary_lim=...)` or `tax.set_ternary_lim`), and `unit_triangle=True` outlines the shares between 0 and 1; dropping or clamping negative shares is data preparation in the figure function. Verified here with a rendered test: such a row is clipped at the unit limits and drawn at widened ones |
| A figure whose size is found by measuring what was drawn | `layouts/grids.py`: `_fit_to_content`, `_legend_rows`, `_clear_title` | DECISIONS 2026-08-02 ("No automatic anything") and 2026-07-01 (explicit GridSpec; no `tight_layout`, `constrained_layout` or `bbox_inches="tight"`): growing the figure from measured tight bounding boxes is the same mechanism under another name. Sizes and bands are declared. (Claude's reading of the two entries; Bobby's to overrule.) |

No exception is left in place. Five painters did more than draw (behavior that existed at
50470f9; the beeswarm's in `idd_beeswarm`) and were on this list until 2026-12-08. What
each did is now its caller's, and `CHANGES.md` at the root shows what the caller writes:
`range_bars_panel` ranked its groups, named its ticks upright at 8 points, set its limits
and, with `relative=True`, divided by the group's mean on a log2 y axis (2161147, 650e667);
`lines_panel` multiplied the values by a unit, drew an anchor line and set the x margin
(456d804); `composition_panel` divided each row by its sum and set the grid (6ae2da3);
`scatter_panel` drew a shaded rectangle and reference lines (d104bd8); `beeswarm_panel` set
both axes' limits (f50d1de: it reads the limits its caller set and raises when they are
still automatic, because the dots are sized against them). The standalone figure functions
(`plot_lines`, `plot_scatter`, `plot_composition`, `idd_beeswarm`) make those calls
themselves and draw what they drew.
`histogram_panel` and `hexbin_panel` count rows into bins, which is how those marks are built
(Claude's reading; Bobby has not ruled on it). `composition_arrows_panel` scales each triple
to the Axes' `ternary_sum` because the ternary Axes does that to every point it is given: an
arrow only ends at its head when both ends are on that scale.

## 8. Stays theirs

| What | Why |
|---|---|
| `number_lines_panel` (the number-line schematic) | Bobby, 2026-12-07 (as recorded in their DECISIONS): "we will not ask them to add it" |
| `extremes_mask` | selects rows; it draws nothing |
| `finish_axes` | replaced by direct calls (axis labels are painter options here; the scale is the cell's; a legend is `axes_legend`) |

## 9. Status

| Group | Contents | State |
|---|---|---|
| A | sections 1, 3 and 4; `beeswarm_panel` from section 2; the negative-share triangle | built and tested: 4893522 (helpers, annotation painters, `layers_panel`), b5164b6 (painter options), 3e751fc (maps), 65155ef (beeswarm) |
| B | the other painters of section 2; `interval_bars(capsize=)`; `per_series` | built and tested: a40ed81 (`per_series`, caps, type fixes), d55330a (`bars_panel`), ba03fbb (histogram, areas, pies, heatmap, hexbin), 5f5271d (ternary arrows) |
| C | section 5 | built and tested: db85151. The 19 layout figures of `lib/examples.py` and `lib/guides.py` render pixel for pixel as before |
| D | section 6 | built and tested: f520361 (`trajectory_explorer`, `HOVER_SCRIPT`, the `interactive` extra). The page writer is not built: its interface is Bobby's to settle |
| Rulings | Bobby's rulings on the items marked "Claude's call", from 2026-12-07 | legends, reference lines and scales: e2803e5 (`xscale` / `yscale` on the cell and on `facet_grid`; `histogram_panel` and `hexbin_panel` bin on the scale of the Axes they are given). Three roles (painter, layout, caller), same day: tick style, limits and margins out of the painters; `hexbin_panel` counts only; text and intervals as separate calls; `ref_lines` back to `h` / `v` (7b44299). Not ruled on, and not blocking: measured figure growth, `facet_grid` defaults |
| Old exceptions | the five painters that did more than draw (end of section 7) | done 2026-12-08: 2161147 and 650e667 (`range_bars_panel`), 456d804 (`lines_panel`), 6ae2da3 (`composition_panel`), d104bd8 (`scatter_panel`, `shaded_region`), f50d1de (`beeswarm_panel`, `beeswarm_limits`). The twelve exemplar pictures are pixel-identical before and after each; `CHANGES.md` lists what a caller writes instead |
| Port | idd-lsae-hdi's figure functions onto these painters and layouts | done by the idd-figures session in their repo, on Bobby's blanket of 2026-12-07; progress in `port_log.md` |
| Callers | their notebooks and Quarto documents | done 2026-12-08 for what the port changed (their 74b3020, 62774da, 9187437; here abeae4c); the calls stale before the port (their list of 2026-12-03) rewritten the same day in 17 notebooks, which their repo does not track; one cell waits for Bobby, and what else is left for him is listed in `port_log.md` |
| Removal | their 15 local painter modules, `lib/figures/layouts/` and 17 test files | done 2026-12-08 on Bobby's yes: their 0347c71 |
