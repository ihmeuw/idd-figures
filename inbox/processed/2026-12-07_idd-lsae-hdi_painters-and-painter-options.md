---
from_repo: idd-lsae-hdi
date: 2026-12-07
slug: painters-and-painter-options
category: feature-request
priority: high
---

## Summary

idd-lsae-hdi asks for seven painters for marks idd-figures has no painter for and four
options on painters it has, with one more item for the queue; each has a working version
with tests in idd-lsae-hdi that you can take or rewrite.

## Context

idd-lsae-hdi draws its figures with idd-figures' painters (installed at 50470f9). How the
list was made: wherever one of your painters draws a figure's mark, the figure was
drawn with it as it is (`lines_panel`, `scatter_panel`, `trajectory_panel`,
`range_bars_panel`, `composition_panel`, `idd_beeswarm`, the map painters), combining two
of them where one call was not enough (an interval as a two-point line of `lines_panel`, a
marker on chosen rows as a `scatter_panel` call on those rows). What is listed below is
what no painter of yours draws.

Paths are relative to the idd-lsae-hdi repo root. The painters are in
`src/idd_lsae_hdi/lib/figures/painters/` and their tests in
`tests/lib/figures/painters/`. They are in that repo's working tree and are not committed
yet. Each follows your painter contract: `painter(ax, df, *, ...)` draws the marks onto
`ax` and returns it; titles, fonts, color bars and placement are the caller's.

## Details

### 1. Painters requested: marks with no painter

| # | Mark | What our figures need from it | Working version |
|---|---|---|---|
| 1 | Histogram | One sample per call (a second call overlays a second sample). A weights column. Bins as a count or as edges. Density scaling. Filled bars, a step outline, or both. A dashed line at the median (the weighted median with weights). A note of how many values the bin edges leave out. One painter serves five of our figure functions. | `histogram_panel` in `histogram.py`; `test_histogram.py` |
| 2 | Bars | Three forms. Stacked: one bar per row, one column per part, positive parts stacked up from zero and negative parts down, an interval (lo and hi columns) at the top of a part, and an offset and width so two stacks sit side by side in a slot. Grouped: bars side by side within a group, upright or horizontal, the value written at the end of each bar. Waterfall: each bar starts where the one before ended, colored by its sign, with a last bar for the total. Whether that is one painter or three is yours to choose. | `stacked_bars_panel`, `grouped_bars_panel`, `waterfall_panel` in `bars.py`; `test_bars.py`. Ignore `range_bars_panel` in that file: it repeats yours. |
| 3 | Bands stacked over x, colored along x by a value | One band per unit; the bands' heights are shares that stack. Each stretch between two x values takes the color of the unit's value at the start of the stretch, through a colormap and a norm, so a band changes color along x. The bands are the mappable for a color bar. (A band of one color is drawn today by the lo-hi band of `lines_panel`; the color change within a band is what is missing.) | `value_areas_panel` in `areas.py`; `test_areas.py` |
| 4 | Row of pies | One pie per row of the frame, one column per part. Wedge angles from the parts' shares, or equal sectors. One radius per pie from a column, or one radius per wedge from the part's value, by radius or by area. A reference ring at the full radius. The pie's name under it. | `pie_row_panel` in `pies.py`; `test_pies.py` |
| 5 | Heatmap | A wide frame as a matrix of colored cells (index down y, columns along x), a fixed color range, each finite value written in its cell. The image is the mappable for a color bar. | `heatmap_panel` in `heatmap.py`; `test_heatmap.py` |
| 6 | Hexbin density | Hexagonal bins colored by the number of rows in each, a log color scale as an option, a minimum count below which a bin stays empty. | `hexbin_panel` in `scatter.py`; `test_scatter.py` |
| 7 | Arrows in the triangle | One arrow per row between two share points (a start triple and an end triple of columns), in one color or colored by a value through a colormap and a norm. Ours is drawn on a plain Axes with a hand-drawn triangle; the request is the same mark on your ternary Axes, beside `composition_panel`. | `composition_arrows_panel` in `composition.py`; `test_composition.py` |

### 2. Options requested on painters you have

| # | Painter | Option | Why no call of yours draws it today | Working version |
|---|---|---|---|---|
| 1 | `scatter_panel`, `trajectory_panel` | A text beside chosen points: `text` (the column written beside the point), `text_where` (a boolean column that selects the rows; every row when None) and a style (font size, offset in points, color; on a path the text takes the path's color). | No painter writes a text beside a data point. | `point_labels` in `annotations.py`, and its calls in `scatter.py` and `trajectory.py`; `test_annotations.py` |
| 2 | `scatter_panel` | `shade`: a key that names the corner of the rectangle its text sits in (`"lower left"`, `"lower right"`, `"upper left"`, `"upper right"`), on a white box. | The text is always centered in the rectangle, among the points. | `_open_shade` in `scatter.py` |
| 3 | `composition_panel` | `edgecolors`, `linewidths` and `marker`, as `scatter_panel` has, so that a second call on chosen rows draws them with an outline or as a cross. | The call takes `s`, `alpha` and `cmap` only. | the `edge_where` and `cross_where` branches of `composition_panel` in `composition.py` |
| 4 | `choropleth_painter` | A hatch on the polygons that have no value. | `missing_color` gives them a fill color only. | `missing_hatch_painter` in `maps.py`; `test_maps.py` |

### 3. For your queue (not needed now)

A triangle scatter that keeps the rows with a negative share. Such a row is drawn where its
three numbers put it, which is outside the triangle, so the frame cannot be clipped to the
triangle as the ternary Axes is. Ours is a plain Axes with a hand-drawn triangle, a limit on
how far the axes reach beyond it, and a corner note that lists the rows beyond that limit
(`triangle_frame` and the `negatives="keep"` branch of `composition_panel` in
`composition.py`). It uses the marks of option 3 and the text of option 1 on that frame.
idd-lsae-hdi retires this figure until idd-figures has it.

## Status: Addressed
**Date:** 2026-12-10
**Response:** Every item is in idd-figures, and idd-lsae-hdi draws with it from its main
(their 603b90c, with their lock at idd-figures bac2a0e). After this note was written the
library took one division of work (`ROLES.md`): a helper does the math and a painter draws
what it is handed, so several asks are a helper and a painter.
`integrations/idd-lsae-hdi/ledger.md` gives the reasoning item by item and `port_log.md`
the port of their figure functions.

Painters (section 1):

1. Histogram: `histogram_bins` (a weights column, bins as a count or as edges, density),
   then `histogram_panel` (filled, outlined or both). The median line is
   `reference_lines` at the median the caller computes, and the note on the values the
   bins leave out is `corner_text`.
2. Bars: one painter. `bar_positions` (stacked or grouped, `base` for a waterfall,
   `interval`, `width` and `offset` within a slot), then `bars_panel` (`horizontal`,
   `value_fmt`).
3. Bands colored along x: `stack_bands`, then
   `areas_panel(color_col=, cmap=, norm=, color_by="segment")`.
4. Row of pies: `pie_wedges` (angles from shares or equal, a radius per pie or per wedge,
   by radius or by area), then `pies_panel(ring=)`. The names under the pies are the
   caller's ticks.
5. Heatmap: `heatmap_cells` and, for the written values, `text_tones`; then
   `heatmap_panel(fmt=)`.
6. Hexbin: `hexbin_bins(mincnt=)`, then `polygons_panel(norm=)`.
7. Arrows in the triangle: `arrow_steps`, then `composition_arrows_panel` on the ternary
   Axes.

Options (section 2):

1. A text beside chosen points: `point_labels(text=, where=)`, a separate painter call
   after the points (on a ternary Axes, on the rows `ternary_xy` returns).
2. The shade's text in a corner: `shaded_region(anchor=)`.
3. `composition_panel(edgecolors=, linewidths=, marker=)`.
4. `choropleth_painter(missing_hatch=, missing_edgecolor=, missing_linewidth=)`.

For the queue (section 3): rows with a negative share are drawn on the ternary Axes once
its limits are widened (`tax.set_ternary_lim`, or `plot_composition(ternary_lim=)`), with
`composition_panel(unit_triangle=)` for the triangle of shares between 0 and 1. The note
that lists rows beyond the limits is `corner_text`.
