---
kind: port log
repo: idd-lsae-hdi
date: 2026-12-07
by: the idd-figures session, in idd-lsae-hdi's tree, on Bobby's blanket of 2026-12-07
start: idd-lsae-hdi 78cad23 (lock on idd-figures c0b6c18; figure code unchanged from 0e3bcb1)
---

# Port of idd-lsae-hdi's figure functions onto idd-figures

The ledger (`ledger.md`) says what replaces what. This file records what was done to their
tree, module by module, and what each change does to a figure and to a call.

## The recipe

The three roles (Bobby, 2026-12-07): the painter is handed an Axes and draws marks; the
layout makes the Axes (position, size, projection, sharing, title, scale); the caller
prepares the values, styles ticks, sets limits and margins, and saves.

Their one-axes figure types (`name(ax, frame, *, options)`) stay, as wrappers: each prepares
its values and calls idd-figures' painters and annotation painters on the Axes it is given.
A wrapper holds no drawing call of its own (`ax.bar`, `ax.plot`, `ax.text`, `ax.scatter`);
it may name ticks, set limits and margins. What leaves every wrapper:

| Option | Where it goes |
|---|---|
| `title=` | the layout: `title=` (figure band), `titles=` / a cell's `title` (panel) |
| `logx=`, `logy=` | the layout: `xscale=` / `yscale=` on the cell or on `facets` |
| `colorbar=` (a bar drawn with `fig.colorbar(ax=ax)`) | the layout: `colorbar=colorbar(ScalarMappable(norm=norm, cmap=cmap), label=...)` on the `norm` object the wrapper is called with |
| `legend=True` (matplotlib's automatic place) | `legend=` is None (no legend), the name of a place, or `axes_legend` arguments with `loc`; a legend for several panels is the layout's `legend=` row |
| `ref_lines` keys `ls`, `lw` | idd-figures' names: `linestyle`, `linewidth` |

New in their tree:

- `lib/figures/layout.py`: `facets` and `one_panel`, which only fill in arguments of
  idd-figures' `facet_grid` and `banded_grid` (facets in the order of first appearance, outer
  tick labels, their margins and font sizes), and `legend_band` (the legend row's height from
  its number of rows). It computes no position and measures nothing. It replaces the
  measuring `facets` of `layouts/grids.py`; panels are named `"{i}_{j}"`, not
  `"panel:{i}_{j}"`.
- `lib/figures/helpers.py`: `panel_legend` (over `axes_legend`), `reference_line_sets` (one
  `reference_lines` call per style), `extremes_mask` (moved; it selects rows), and
  `legend_options` (a type's `legend=` argument over the type's defaults; None stays None).
- `lib/figures/layout.py`, added with `levels.py`: `titled(body, figsize=, title=,
  margins_in=)` for a composite figure of a declared size with the house title band and
  margins (it fills in `banded_grid`), and `text_inches(texts, fontsize)`, the room the
  longest of some names needs from its character count (0.6 em per character), for a
  `margins_in` that depends on the names. `facets(row=...)` with no `col` stacks the panels
  in one column (`facet_grid` alone wraps a single facet variable into `ncol` columns).

Not kept from `layouts/grids.py`: `_fit_to_content`, `_legend_rows`, `_clear_title` (a figure
that grows by what was drawn). A figure whose content needs more room than a margin or a
band has now says so: `margins_in=`, `legend_per_row=` / `legend_entry_in=`, `headroom=`,
`colorbar_w=`.

## How "same content" is checked

Most figure sizes change (nothing grows to fit), so pixels cannot be compared for them; the
figures that keep their size (the maps, the schematic) are compared by pixel as well
(`compare_png.py` in the scratch label). Their step-7
driver (140 cases over the 35 figure types) was copied to the port's scratch label on their
output node and given a content record per case: for every Axes, each artist's data (count,
digest, min, max, sum), colors, widths, z-orders, texts, tick labels, limits, scales, the
legend's entries and corner; plus how far anything is drawn past the figure's edge. The
baseline records come from an export of their source at 78cad23 and the unchanged driver
(the pictures drawn with them are pixel-identical to the first baseline, 138 of 138). A
ported case is SAME when every Axes record matches one of the baseline; band text positions
and artist order within an Axes are not compared.

Where the baseline drew a legend inside a panel at matplotlib's automatic place, the driver
case now passes the corner the baseline shows.

From `levels.py` on, a record also holds `marks`: every dot of the scatter layers (x, y,
face, edge, size, line width, z-order), the same without x, and every straight segment
(ends, color, width, z-order), each as a multiset. Two Axes with the same marks split into
different layers, or drawn by a different artist (a 2-point line and a segment of a
`LineCollection`), compare equal there. The comparison prints it per Axes.

## Modules

| Module | Types | Commit (idd-lsae-hdi) | Driver cases | Content |
|---|---|---|---|---|
| `loss.py` | 29 waterfall, 30 hexbin | 0768be3 | 6 | 6 same |
| `compare.py` (+ the two ECDF figures of `ihdi_compare.py`) | 8 ECDF, 21 grouped bars | 224235f | 7 | 7 same |
| `levels.py` (+ the time series and agreement heatmap of `ihdi_compare.py`) | 10, 11, 13, 20, 23, 24, 25, 26, 27, 28, 31, 32 | 929746a | 52 | 21 same; 31 differ as listed under levels.py; 0 past the edge |
| `spec_histograms.py` | 6 histogram, 7 and 33 its two figures | 9b42b57 | 12 | 12 differ in the artist only (bars to one step shape); edges and heights of all 85 layers equal to 1e-14 |
| `scatter.py` | 14 quadrant scatter, 9 scatter matrix (and 5, which calls 14) | 76dba09 | 10 | 3 same; 7 differ in artist kind only (open-sided shade, step histograms); dots, limits and legends equal |
| `timeseries.py` | 12 composition time series | 64bdd62 | 4 | 4 differ in artist bookkeeping only; band polygons, lines, colors, limits and panel positions equal (dump) |
| `dispersion.py` | 15 paths, 16 AID grid, 22 range bars | a8b51fa | 11 | 9 same; 2 (type 22 at the default pair offset) differ in the mean tick's width only |
| `composition.py` | 18 triangle of shares, 19 trajectory arrows | cfd9788 | 9 | every form is now on a ternary Axes, so the records cannot be compared; a dump mapped to one plane agrees in all 9: dots, colors, edges, markers, arrows, labeled rows, off-frame note |
| `maps.py`, `spec_maps.py`, `linked.py` (`transform_anatomy.py` needed no edit) | 1 choropleth, 2 and 3 spec maps, 4 anatomy, 5 and 34 linked | eadfe8e | 28 | pixels: 23 identical to the baseline; 1 (the hatched map) has the layout's frame; 1 (type 34 with a title) is 0.3 in taller; 3 differ only in the corner note and the title's place, both logged under earlier modules |
| `aid_explorer.py`, `schematic.py` | 17 plotly explorer, 35 number lines | bace931, 6cbdc0d | 4 | 17: the data written into the page are byte-equal; 35: pixels identical (the titled case differs in the title's place) |
| `dispersion.py`, `aid_explorer.py`, `levels.py`, `layout.py` on idd-figures' order rule | 15, 16, 17, 26 | 03182a5 | 140 (all) | pixels: 137 of 138 identical to the run at bace931; 1 (type 15 with year labels) has a label over another unit's marker; the explorer pages' data equal |
| `linked.py`, `transform_anatomy.py`, `maps.py`, `spec_maps.py` on `map_cell` | 4, 5, 34 (2, 3 for the extent helper) | eaccc16 | 140 (all) | pixels identical |

### loss.py

- `waterfall_panel`: `title=` gone. Bars come from the new `waterfall_bars(frame, ...)`
  (slot, label, value, base, kind) and are drawn by `bars_panel(base=, hue="kind")`; the
  piece names are set on the Axes by the wrapper (45 degrees, 7 points, as before).
- `hexbin_panel`: `title=`, `colorbar=`, `log=` gone; `norm=` new (`LogNorm()` for log
  counts). The bar is the layout's, on the same `norm`.
- Driver: two cases declare room (`margins_in={"bottom": 0.8}` for turned tick labels;
  `colorbar_w=0.8` for the bar's label).

### compare.py

- `plot_ecdf`: `title=`, `logx=` gone; `legend=` is a place (default None, was a legend at
  the automatic place).
- `plot_scores`: `title=` gone; `legend=` as above. The frame is melted and drawn by
  `bars_panel(arrangement="grouped")`; the zero line is `reference_lines`; the notes are
  `point_labels` on the axis transform. One behavior change: a missing value draws no bar
  and no value text (the local painter drew an empty bar and wrote "nan").
- `ZERO_LINE` uses `linestyle` / `linewidth`.
- `ihdi_compare.save_distributions`: both ECDF figures through `layout.facets`, the log axis
  as `xscale`, the legend row sized by `LEGEND_ENTRY_IN = 2.0` inches per entry (new
  constant; the old row wrapped by measuring).

### levels.py

Signatures. Gone from every type: `title=`, `logx=` / `logy=` / `log=`, `colorbar=`.
`legend=` is None, a place, or `axes_legend` arguments; the default is None except where the
old default already named a place or the type's geometry leaves a corner free:
`series_grid` "upper left" (top panel), `ranked_dot_grid` "upper right", `pie_row_panel`
"lower center", `stacked_share_panel` "upper left". `signed_stack_panel(legend_outside=True)`
still draws its row under the axes. New arguments: `scatter_panel(norm=, xlim=, ylim=)`,
`heatmap_panel(norm=)`, `pie_row_panel(max_radius=)` (points; None fills the row), and
`heatmap_margins(rows, columns)` for the `margins_in` of the layout holding a heatmap.
`ranked_dot_panel(zero_line=None)` reads the Axes' scale (no line at zero on a log axis).

What draws each type now:

| Type | Drawn by |
|---|---|
| 10 series, 11 series grid | `lines_panel` (band, lines, markers), `reference_lines` |
| 13 scatter | `scatter_panel` (groups as `hue`, a value as `color_col` on `norm`), `interval_bars`, `point_labels`, `reference_lines` |
| 20 signed stack | `bars_panel` (stacked, intervals with `err_style`), `reference_lines` |
| 23 ranked dots, 24 its grid | `interval_bars`, `scatter_panel` layers (filled, hollow), ticks named by the wrapper |
| 25 strips | one `scatter_panel` call with `jitter` / `seed`, `interval_bars` for the center bars, `reference_lines` for the separators |
| 26 beeswarm | idd-figures' `beeswarm_panel` |
| 27 pie row | `pies_panel` (radii in points, ring), `point_labels` for the names, `legend_handles` |
| 28 heatmap | idd-figures' `heatmap_panel` on a frame melted by position |
| 31 stacked shares | `areas_panel` |
| 32 dumbbell | `interval_bars` (interval and connector), two `scatter_panel` layers |

The 31 driver cases whose records differ, by cause. In all of them the values drawn, their
colors and their order are those of the baseline.

- Band z-order (types 10, 11; 7 cases): the uncertainty band is at z-order 1
  (`lines_panel`), was 0. Lines are at 2 in both. It shows only where a grid is drawn below
  the artists: the band is then over the grid lines.
- View under an identity line (type 13; 3 cases): idd-figures' identity and sloped lines do
  not enter the data limits; the local `axline((0, 0), slope=1)` put the origin in view. The
  view is now the data's. `scatter_panel(xlim=, ylim=)` fixes a view. No module under `src/`
  draws an identity line; two notebooks do (`HDI_trends_A0`, `scratch/education/
  algeria_education`).
- Layers regrouped, same marks (types 23, 24, 25; 9 cases): one scatter layer per group or
  one for all strips, where there was one per strip or one for all. The strips' rows are
  drawn strip by strip so the jitter is the baseline's.
- Caps of the intervals on bars (type 20; 1 case): `interval_bars` draws caps as markers
  (`|`, `_`), the local painter as `errorbar` cap lines. Same ends, same segments.
- Beeswarm (type 26; 1 case): dot positions agree to 5e-9; one x rounds differently in the
  record.
- Pies (type 27; 5 cases): wedges are one collection sized in points, not `Wedge` patches in
  data units with an equal aspect. Pictures compared by eye: same angles, radii and ring.
  The Axes is no longer shrunk to an equal aspect, so in a panel taller than the row the
  pies sit 0.06 in higher and the legend 0.24 in lower (case `ideal_ring_area`).
- Heatmap (type 28; 3 cases): a mesh, not an image. Cells fill the panel (no equal aspect:
  a square panel gives square cells, as `ihdi_compare.save_agreement` declares); the cell
  text is black or white by the cell's luminance (was white above a value threshold: white
  on yellow in the viridis case). Row and column order as before.
- Stacked shares (type 31; 3 cases): `fill_between` areas with a zero-width edge in the
  face color, where `stackplot` had no edge. Nothing visible.

Other appearance differences, not driver cases:

- A color bar built from `ScalarMappable(norm, cmap)` is opaque. Where the marks are
  translucent the caller passes the marks' alpha: `colorbar(..., alpha=0.8)`.
- The agreement heatmap's title is the house panel title (9 points, was 12).
- `ihdi_compare.save_timeseries`: the legend row is sized by `LEGEND_ENTRY_IN`, as the ECDF
  figures.

Driver cases that declare room the old layout grew by measuring: `margins_in` for long tick
names (type 10 bins, 26 horizontal, 32 default), for a y label beside wide tick labels (13,
20), for the group names above strips (25 rows), for a heatmap's names and axis labels (28).

### spec_histograms.py

- `panel`: `title=` and `logx=` gone (a cell's `title` and `xscale`). Each layer is drawn by
  `histogram_panel`. The module now holds `weighted_median` (moved from the local painter,
  unchanged) and `clip_note` (the text and the corner of the note on values outside the
  bins); the median is drawn with `reference_lines(v=[...])` and the note with
  `corner_text`. The x range of edge bins and the hidden y ticks are set by `panel`.
- A layer's style (`styles`, `LAYER_STYLES`) holds `histogram_panel`'s look arguments plus
  `clip_note` and `median_style`; `median_style` and `ref_lines` use `linestyle` /
  `linewidth`. `ref_lines` may be a sequence (one mapping per style).
- `figure_indices`, `figure_data_to_hdi`: panel titles are the cells' (`title_kwargs`
  13 points, as before). `_framed` is unchanged: it was already an idd-figures `grid`.
- Check: the records differ in `patches` only (40 or 80 `Rectangle`s per layer became one
  `StepPatch`). A dump of every layer from both sources (face color, edges, heights,
  z-order; outline color, width and heights) is equal in all 12 cases.
- Appearance: the clip note is anchored 4 points inside its corner (was 1.5% / 3.5% of the
  axes); a number of bins on a log axis is now of equal width in log space (the old
  `logx=True` drew linear bins on a log axis; no driver case or `src/` caller used it).
- Driver: the case with a second x axis declares `margins_in={"top": 0.4}`.

### scatter.py

- `plot_left_behind`: `title=` and `colorbar=` gone; `norm=` new (the object the layout's
  bar is built on; `limits` still makes one when none is given). Two legends, each with the
  place its old default had: `legend="upper left"` (the groups') and
  `class_legend="upper right"` (the probability classes', titled); None draws none. A dict
  now goes over the type's defaults (font size 7) where it used to replace them.
- The marks, the shade and the class handles are idd-figures' `scatter_panel`,
  `reference_lines` and `legend_handles`. The shade is the open-sided rectangle (drawn to
  the axes' edges at draw time; the old one froze the limits where they were). Its text
  keeps the white box and sits 4 points inside the corner (was 2% of the range).
- `plot_scatter_matrix` is `pair_grid` with `scatter_kwargs` (no edge, one color), the house
  title band and margins; tick labels 6 points and axis labels 8 are set by the function.
  Panels are named `"{i}_{j}"` (were `"panel:{i}_{j}"`); the scatters of a row share y (the
  old ones had equal ranges without being linked); panels are `panel` inches each, so the
  figure is the spacing larger.
- Check: marks, limits, ticks and legends equal in all 10 cases; the diagonal histograms'
  edges and heights equal (dump); the shaded quadrant compared by eye.
- Driver: the color bar of the color-by-value case is the layout's, with the marks' alpha;
  three cases declare `margins_in={"left": 0.85}`.

### timeseries.py

- `plot_composition_timeseries` keeps its signature. The bands are `areas_panel(color_col=,
  color_by="segment" | "series", linewidth=0)` and the unit lines `lines_panel(color_col=,
  color_by=, lw=1.5, x_margin=None)`; the group's line is a plain `lines_panel` call. The log
  panel is the cell's `yscale="log"`. The bar is `inset(colorbar(ScalarMappable(norm, cmap),
  label=...), name="colorbar", ...)` in the grid's third column, on the `Normalize` the bands
  and lines use.
- Caller-level, in the module's own `_unit_bands` / `_unit_lines`: the band panels' limits
  (the x range, zero to the highest stack), the units' order on the line panels (their order
  in the frame), and for `per_segment=False` a column with each unit's value at its first
  year (`color_by="series"` needs one value per series).
- `layout.titled` takes `panel_title_h`: inches kept between the title band and the body for
  the body's panel titles, used only when a title is drawn. The old layout found that room
  by measuring the drawn panel titles and moving the title to the top of its band.
- Check: the records differ in bookkeeping only (edge color listed at zero width, one line
  width per segment). A dump from both sources of every band polygon, line, mapped color,
  axis limit and panel position agrees: lines and colors exactly, band vertices within 2e-7
  (the old painter summed the float32 shares in float32), panel positions exactly.
- Appearance: with `per_segment=False` a band is one polygon instead of one per year-to-year
  stretch (same outline and color). The color bar is 0.70 of the panels' height and 0.25 of
  its column wide, at 0.15 from the column's left (was 0.62, 0.22 and 0.19: the old nested
  grid's default spacing took the difference). With a title the figure is 0.3 in taller and
  the title is centered in its band (was at the band's top).
- Stricter: `areas_panel` raises when a unit has no row at some year, or a share is missing
  or negative; the old pivot drew a hole. No driver case has one.

### dispersion.py

- `aid_vs_level_panel`: `title=` gone; `legend=` is None (the default, as before), a place
  or `axes_legend` arguments (font size 8 underneath). `ref_lines` and the cutoff line use
  `linestyle` / `linewidth`.
- A path is idd-figures' `trajectory_panel`; its interval bars at the end years and the
  years beside their points are `interval_bars(where=...)` and `point_labels(where=...)`
  calls. The module's `_paths` makes the three calls one unit at a time, in the frame's
  order of units: `trajectory_panel` draws its groups sorted by key, which would reorder the
  legend, and one unit at a time also keeps the old layering. The background dots, the
  marked year and the single-year dots are `scatter_panel`; the background lines and the
  curves are `lines_panel`.
- `plot_aid_inequality_grid`: `layout.titled(..., panel_title_h=0.3)`. The shared limits are
  still set by the figure function after the grid is built.
- `plot_inequality`: the bars are idd-figures' `range_bars_panel`; the rows under them (the
  group names' room, the legend) are rows of a grid with their heights in inches, built by
  `layout.titled` with the function's own margins. Nothing is measured.
- Check: types 15 and 16, all 8 cases, same records (marks, limits, legend entries). Type
  22: the case with `pair_offset=0.24` is the same; the two at the default offset differ in
  the mean tick only.
- Appearance: the interval bars are line collections (were one `Line2D` each; butt caps
  instead of projecting, on 0.6-point lines). With a title, type 16 is 0.3 in taller and
  both figures' titles are centered in their band. Type 22's mean tick is 0.190 of a slot
  to either side (was 0.189): the old painter used `min(bar_width / 2, 0.9 * pair_offset)`,
  idd-figures' uses `bar_width / 2`. With a `pair_offset` under 0.21 the old tick got
  narrower and the new one does not; no caller in their tree passes one.
- Driver: three type 15 cases name the legend's place (`"upper right"`).

### composition.py

- Both types are drawn on a `projection="ternary"` Axes in every form (the keep and clamp
  forms and the arrows were on a plain Axes with a hand-drawn triangle). `title=` and
  `colorbar=` gone; `norm=` new (the object the layout's bar is built on; `limits` makes one
  when none is passed, else the range of the color column in the rows the rule keeps, as
  before).
- Decided in the module before the painter is called, each a function with a test:
  `shares_to_draw(frame, components, negatives)` (drop, keep or clamp a row with a negative
  share; divide by the row sum), `off_frame(shares, max_extent)` (their rule, unchanged: more
  than `max_extent` left of, right of, below or above the triangle in the plane of the old
  drawing), `ternary_limits(shares)` (the triangle that holds the rows drawn, 0.05 past the
  lowest negative share).
- The keep form: `set_ternary_lim` widens the Axes, `composition_panel(unit_triangle=True)`
  outlines the shares between 0 and 1, and the note is `corner_text`. The red edge and the
  `x` rows are two `composition_panel` calls on one `norm` (`edgecolors` / `linewidths`,
  `marker="x"`); the text beside points is the painter's `text` / `text_where`.
- Kept exactly, including two oddities of the old drawing (Bobby's to simplify or not): a
  row between `max_extent` and `max_extent + 0.05` beyond the triangle is named in the note
  and still drawn (the old frame had a 0.05 margin), without a text of its own; and the drop
  form draws no edge, cross or text whatever is passed.
- `plot_trajectory_triangle` is `composition_arrows_panel`; `labels=None` still names the
  corners by the start columns.
- `composition.MARGINS_IN` (`top` 0.6, `right` 0.7): the room the corner names of a triangle
  panel need, for the layout's `margins_in`. The old layout grew to fit by measuring.
- Check: `dump_triangle.py` / `compare_triangle.py` in the scratch label map the old plane
  onto mpltern's (a shift and a scale) and compare per panel. All 9 cases: places within
  2e-16, mapped colors, edge widths and colors, sizes and marker kinds equal; arrows' tails
  and steps within 2e-16; the same rows labeled; the same off-frame note. In the real-data
  keep case 203 of 204 rows are drawn in both (the 204th is the one named in the note).
- Appearance: the keep and clamp forms and the arrows now have the ternary Axes' frame,
  ticks and (with `gridlines=True`, the default) grid; the corner names are the Axes'
  labels (rotated along the sides at the two lower corners); the note sits 4 points inside
  the Axes' upper left corner. A missing text is skipped (was written as "nan").
- Driver: the nine cases pass `projection="ternary"`, `margins_in`, and the bar as
  `colorbar(ScalarMappable(norm, cmap), label=, alpha=)` with the marks' alpha.

### maps.py, spec_maps.py, linked.py

- `maps.py` imports nothing local. `category_codes` and the category scale are
  `idd_figures.lib.colors` (`categorical_scale` returns `(cmap, norm, colors)`; `map_scale`
  adds the labels). The hatch is the panel's `missing_style` (`maps.MISSING_HATCH`: `///`,
  edge `0.3`, 0.3 points); the ocean is the panel's `ocean="fill"` (`maps.OCEAN`), which a
  preview keeps. `colorbar_content` paints idd-figures' `bin_legend_panel` directly.
- `map_content` takes `ocean=` (default True); `finish_map_cells` lost `ocean=` and keeps
  two things idd-figures has no public call for in a grid of one's own: the map cell's
  aspect and the preview mark (`fig._idd_preview`). See the open points.
- `plot_choropleth`: the row declarations moved to `_rows` (tested); no signature change.
- `spec_maps.py`: each panel asks for `ocean="fill"`; `ocean_fill` is no longer called.
- `linked.py`: the house `layout.titled`. Type 34 under a figure title keeps
  `ROW_TITLE_H` (0.3 in) for the name over the first row's path panel.
- Check: pixel comparison of the PNGs (`compare_png.py` in the scratch label; the records
  do not hold an Axes' background). Types 1, 2, 3: 18 of 19 identical. Types 4, 5, 34: 3 of
  9 identical; the others differ only in what earlier modules changed (the clip note and the
  quadrant note 4 points inside their corner, the title centered in its band) and in the
  type 34 height below.
- Appearance: a map drawn with `hatch_missing=True` now has the same frame as every other
  map. The old hatch layer was a `GeoDataFrame.plot` onto the finished Axes, which reset
  the aspect to 1 / cos(mid-latitude of the hatched units): 1.033 in the driver case, so
  that map was drawn 3% narrower than its cell. The same 610 units are hatched, in one layer
  (z-order 2) instead of a flat fill under a hatched copy (2 and 2.5). No script or notebook
  of theirs passes `hatch_missing`. A titled type 34 figure is 0.3 in taller.

### aid_explorer.py, schematic.py

- `plot_aid_explorer` is `trajectory_explorer` with their columns, names and rounding
  (`DECIMALS`: x 4, y 5, hover columns 3; `YEAR_NAME`). `hover_template` and `POST_SCRIPT`
  are gone; `write_aid_explorer` stays theirs and writes `HOVER_SCRIPT`.
- Check: the `Plotly.newPlot` call of both driver pages against the baseline pages. Equal
  byte for byte once four style numbers are spelled alike (`1` / `1.0`) and two layout keys
  are in the same order; x, y, hover data, names and tooltips are identical. The hover
  script differs in its variable names only.
- `number_lines_schematic` takes no `title`. `number_lines_panel` (the painter they keep)
  now draws the notes (`notes=`, `note_style=`) and no longer sets limits or hides the
  axes; the type function does (`SIDE_PAD`, `ROOM_BELOW`, `ROOM_ABOVE`). Pixels identical.
- `helpers.legend_options`: `legend=True` / `False` raise a TypeError that names the three
  values (None, a place, `axes_legend` arguments); they used to fail on a dict update.

### After the module phase (2026-12-08): the order rule, the map cell and the range bars

Two rulings of Bobby's on what the port found (DECISIONS 2026-12-08), built in idd-figures
(aec5a1a, d4cf5b0) and taken up in their tree on a lock at d4cf5b0.

- One default order. A painter or layout given no order takes its series, groups,
  categories and facets where they first appear in the rows (`frames.level_order`); nothing
  is sorted. `hue_order` (lines, bars, areas, pies, scatter), `row_order` / `col_order`
  (`facet_grid`) and the paths of `trajectory_panel` and `trajectory_explorer` used to fall
  back to the sorted values. The path painters take `group_order`; the beeswarm's `order` is
  `category_order`. Their wrappers already passed an order wherever one mattered: with only
  the renamed argument changed, all 138 pictures were pixel-identical under the new rule.
- `dispersion._paths` (03182a5): one `trajectory_panel` call for all paths of a panel, one
  `interval_bars` and one `point_labels` call colored by unit (`hue=`), where there was one
  of each per unit. Appearance: a year label is now drawn over every path marker; the loop
  drew it under the markers of the units after its own. 50 pixels in one driver case
  (`t15__background_lines_marks`; crops in `crops/paths_layer_*.png`).
- `plot_aid_explorer` passes `group_order=sorted(unit ids)`, the trace order the page had.
  `layout.facets` takes its facet keys from `level_order`.
- A map as a cell of any grid: `layouts.maps.map_cell(gdf, value_col, cmap=, norm=, ...)`.
  A cell's content can ask its cell for a projection, an aspect and the preview mark
  (`Paint.projection` / `aspect` / `preview`); the grid applies them. `map_panel` and
  `map_facet` build their map cells through the same function, so the aspect and the
  preview mark are set in one place. `geometry.bounds_extent` is the extent of a frame.
- Their three mixed figures (eaccc16) call `map_cell` with the house ocean and missing
  color. Removed from `maps.py`: `map_content`, `finish_map_cells` (which wrote
  `fig._idd_preview`) and `bounds_extent`. No notebook or document of theirs used them.
- Checks at eaccc16: their suite 1597 passed, 7 skipped; mypy clean; all 140 driver cases
  drawn (`map_cell/` in the scratch label), nothing past a figure's edge.

A third ruling the same day (DECISIONS 2026-12-08): `range_bars_panel` ranks nothing.

- idd-figures 2161147: the painter draws its groups where they first appear in the rows, or
  in `group_order` (a listed group with no rows is an error). It used to sort them by the
  second year's median, which is a statistic computed in a painter. A frame sorted by
  super-region and then by size within one, with `color_by` the super-region, is drawn in
  that order.
- Their c19874a (lock at 2161147): `plot_inequality` does the ranking it shows. `order=` is
  `"median"` (the default: the groups by the second year's median, the picture as before),
  `"frame"` (as the rows list them) or the group ids in order; `inequality_order` returns
  the list and the function passes it as `group_order`.
- Check: type 22's three driver cases are pixel-identical to 2026-12-07 (`range_order/` in
  the scratch label). Their suite at c19874a: 1599 passed, 7 skipped; mypy clean.

The rest of what that painter did beside drawing went the same day, under the rulings of
2026-12-07 (a painter never sets a scale; painters set no tick style, limits or margins;
no statistic in a painter). The ledger had listed these as old exceptions left in place.
This was Claude's application of those rulings, not a new ruling of Bobby's.

- idd-figures 650e667: `range_bars_panel` draws the values it is given and names its group
  ticks. `relative=` is gone (a TypeError); the painter no longer divides by the group's
  mean, sets a log2 scale, the limits 0.25 to 4 or the line at 1, starts the y-axis at 0,
  trims the x-axis, or turns the names upright at 8 points. `exemplar_range_bars_two_panel`
  does all of it as a caller; its picture is pixel-identical to the one before.
- Their 1e5c5d9 (lock at 650e667): `plot_inequality` does it. The lower panel's values are
  `relative_to_group_mean` (new, public: each statistic and each unit value over the mean
  of its group and year); the log2 scale is declared on the cell (`RELATIVE_SCALE`); after
  the grid is built the figure function sets the limits (`RELATIVE_LIMITS`, the upper
  y-axis from 0, the x-axis trimmed to the groups), draws the line at 1 with
  `reference_lines` (`MEAN_LINE`) and styles the names (`BAR_NAMES`).
- Check: type 22's three driver cases are pixel-identical to 2026-12-07 (`range_roles/` in
  the scratch label). Their suite at 1e5c5d9: 1601 passed, 7 skipped; mypy clean.
- One difference at an edge no frame of theirs has: a group whose mean is exactly 0 was
  drawn undivided by the old painter (`if transform:`); the division now gives no finite
  value and nothing is drawn for it.

The four other painters on the ledger's list of old exceptions went the same day, on
Bobby's go for the plan that named them, under the same rulings of 2026-12-07. Each was
changed in idd-figures (its twelve exemplar pictures pixel-identical before and after), then
taken up in their tree on a new lock, and the driver cases that use it were compared with
2026-12-07 before the next painter was touched.

| Painter | idd-figures | What the painter stopped doing | Theirs | In their tree | Compared |
|---|---|---|---|---|---|
| `lines_panel` | 456d804 | multiplying the values by a unit (`value_scale=`), drawing a vertical line (`anchor=`), setting a 1% x margin (`x_margin=`) | fb84927 | the eight calls that passed `x_margin=None` to switch the margin off pass nothing; none used the other two | types 6 to 35: 112 of 113 identical (the one is type 15's label layering, above) |
| `composition_panel` | 6ae2da3 | dividing each row by its sum (`normalize=`), setting the grid (`gridlines=`) | c9de814 | `plot_composition_triangle` sets the grid after the painter calls (`GRID_WIDTH`) and passes neither | types 18, 19: 9 of 9 |
| `scatter_panel` | d104bd8 | drawing a shaded rectangle (`shade=`) and reference lines (`ref_lines=`) | 6ee21c6 | `plot_left_behind`'s panel calls `annotations.shaded_region` (new in d104bd8) just before its last layer of dots, where the painter drew the rectangle | types 5, 13, 14, 30: 19 of 19 |
| `beeswarm_panel` | f50d1de | setting both axes' limits (`value_lim=`, `value_stretch=`, `edge_pad=`); it raises when the limits are still automatic | c036f90 | `levels.beeswarm_panel` sets them first with `beeswarm_limits` (new in f50d1de) and takes `margin` as an argument, so the limits and the placing use the same one | type 26: 3 of 3 |

- Nothing replaces `normalize`: the ternary Axes places a row by its shares of the row's
  sum, so the dots and texts were pixel-identical with and without the division.
- The standalone figure functions of idd-figures (`plot_lines`, `plot_scatter`,
  `plot_composition`, `idd_beeswarm`) make the removed calls themselves, as callers, and
  draw what they drew (four `idd_beeswarm` pictures compared as well).
- Two of their local painter modules wrap a changed painter (`painters/composition.py`,
  `painters/scatter.py`; both wait for the removal gate). They were changed to behave as
  before: the first divides and sets the grid itself, the second calls `shaded_region`.
- A beeswarm as a cell of a grid: the cell's content is a function that sets the limits and
  then calls the painter, as their `levels.beeswarm_panel` does.
- Check after all four, their tree at c036f90 on a lock at f50d1de: all 140 driver cases
  drawn in one pass (`roles_all/` in the scratch label), 137 of 138 pictures pixel-identical
  to 2026-12-07; the one that differs is `t15__background_lines_marks`. Their suite: 1604
  passed, 7 skipped; mypy clean on 168 files. idd-figures at f50d1de: 717 passed.
- `CHANGES.md` at the root of idd-figures (new) lists each commit since 50470f9 that makes
  an existing call fail or draw something else, with what the caller writes instead.

## State at the end of the module phase

- No figure function imports their local painters or layouts except `schematic.py`, which
  imports `painters/schematic.py` (kept by Bobby's ruling).
- All 140 driver cases were drawn in one pass at bace931 into `final/` of the scratch
  label: 140 ok, 0 failed, nothing drawn past a figure's edge, and the 138 pictures are
  pixel-identical to each module's own run at its commit. The two commits after it changed
  the schematic (re-run, identical) and the legend error (no driver case passes a bool).
  Their suite: 1598 passed, 7 skipped; mypy clean on 168 files.
- `docs/figure_reference.md` (b465b2a): §1 says who is asked for what and where a title, a
  scale, a color bar, a legend and reference lines are passed; the type table and the
  catalogue are regenerated by a copy of their generator kept in the scratch label
  (`reference/`), with `layout.py` and `helpers.py` in place of `layouts/grids.py` and the
  painter section reduced to the one kept.

## What changed for a caller

`callers/signature_changes.json` in the scratch label lists every argument removed, added
or with a changed default, per function (from `inspect.signature` before and after). In
short: `title=` gone from 20 one-axes types; `logx=` / `logy=` / `log=` gone from 6;
`colorbar=` gone from 6 (5 gained `norm=`); the default `legend=True` is `None` in 8 types
and a named place in 4; `ref_lines` keys are `linestyle` / `linewidth`. Added after that
list was written: `plot_inequality(order=)`, default `"median"`, the public
`relative_to_group_mean`, and `levels.beeswarm_panel(margin=)`, default 0.5; no call needs
to change.

`callers/scan_callers.py` reads their notebooks (on disk, untracked), the Quarto documents
and `src/` outside `lib/figures`, and checks each call of a figure function against the
current signatures (static; nothing is run). Outside the `_before_*` copies:

| File | Findings | In files | What |
|---|---|---|---|
| `callers/from_port.tsv` | 81 | 17 | calls the port changed: `title=` (19), no `legend=` where the default was automatic (23), `legend_handles` / `mappable` / `colorbar_label` of the old `facets` (15), `legend=False` (11), a legend dict without `loc` (5), `ls` / `lw` keys (5), `colorbar=` (2), `logx=` (1) |
| `callers/at_removal.tsv` | 55 | 16 | imports of `layouts.grids.facets`: these run today and break when the local layouts are removed (14 notebooks, 2 Quarto documents) |
| `callers/stale_before_port.tsv` | 129 | 21 | calls that already failed before the port: names their rewrite of 2026-12-03 removed (99), arguments it removed (30) |

Not found by a static scan: arguments built in a variable, and panels looked up by their
old names (`"panel:0_0"` is now `"0_0"`).

## The removal gate

Done 2026-12-08 on Bobby's yes (their 0347c71), after the callers below were moved off
them. Removed: 15 painter modules (every module of `lib/figures/painters/` but
`__init__.py` and `schematic.py`), `lib/figures/layouts/` (2 files), and their tests (17
files): 34 files, 4,793 lines with the two descriptions that named them. After it: ruff
clean, mypy clean on 151 source files, 1510 passed and 7 skipped. The evidence before it:
with those modules made unimportable (`removal_check/blocker.py`, a pytest plugin in the
scratch label) and their own tests left out, the suite gave 1499 passed, 7 skipped, and all
19 figure modules imported. What still imports them: the notebooks' backup copies in
`_before_*/` and the 10 builder scripts under `notebooks/scratch/`.

## The callers: their notebooks and Quarto documents (2026-12-08)

Each notebook was copied to `_before_20261208/` beside it before its first edit (their
convention), edited by exact replacement in its code cells (stored outputs untouched), and
checked by executing a copy top to bottom into the scratch label. `notebooks/` is not
tracked in their repo; the two Quarto documents are (their 9187437).

Fixed: the port-changed calls in 15 notebooks, one helper module beside them
(`notebooks/scratch/spec_playground_lib.py`) and 2 Quarto documents. In 2 more notebooks
(`left_behind`, `first_submission/stats/results_hdi`) only imports of names that were
removed before the port and that nothing uses were taken out.

| Change in the call | Where it went |
|---|---|
| import of `lib.figures.layouts.grids.facets` (55 lines in 16 files) | `lib.figures.layout.facets` |
| `legend_handles="panels"` (12 calls) | `legend="panels"`, restored in their layout wrapper (74b3020), in 11; an explicit `legend_handles(...)` pair in the one whose marks carry no labels (pies) |
| `legend_handles=<pair>` | `legend=<pair>` |
| `"legend": False` | `None` |
| an in-panel legend with no place (old default `True`, or a dict without `loc`): 12 places named, for 13 calls | the name of the corner matplotlib's automatic placement chose before the port, computed in the run copy with matplotlib's own rule on the drawn figure |
| `title` in a type's options | the layout's `title=` |
| `logx` in a type's options | the layout's `xscale="log"`; for one panel of a grid, a function of the panel (abeae4c, their 62774da) |
| `ls` / `lw` in a reference line | `linestyle` / `linewidth` |
| `mappable=` / `colorbar_label=`, the types' own `colorbar` option | `colorbar=colorbar(ScalarMappable(norm, cmap), label=...)` on the norm the type is called with |
| a triangle on a plain Axes with its own bar (the old default) | `projection="ternary"`, `MARGINS_IN`, the bar through the layout; under a figure title, `one_panel(headroom=...)` for the top corner's name |

Runs of the copies, of the 17 edited notebooks and the one that uses the helper module:
8 run top to bottom with no error; 8 fail only in cells that were stale before the port
(their list of 2026-12-03) or, in one, on a missing data file; `floor_squeeze_left_behind`
cannot run (its first cells import names removed before the port), so its one edited call
is checked by the static scan only; `figure_vignette` has those stale cells and the one
port-caused cell that is not fixed. That is cell 38, two triangles side by side that each
had its own color bar on its own range: `facets` gives one bar per figure, so a rewrite
changes either one panel's colors or the arrangement, and it waits for Bobby. The table
per notebook is `notebooks_fix/results.md` in the scratch label. The static scan run again
finds no old-layout import, no boolean legend, no `ls` / `lw` and no `logx` outside the
backups and the cells that were already stale.

What the static scan of 2026-12-07 could not see, found by running: options inside a
`lambda` of panel options; options swallowed by a type's `**engine`; a removed default
(the triangle's own bar and its plain-Axes form, the automatic legend); the helper module
beside the notebooks. `specs.PRIMARY`, removed before the port, stops 18 notebooks at their
first cells: the copies were run with `specs.default_spec()` in its place and the
notebooks keep their line, because which spec a notebook reads is Bobby's.

Not touched: 10 builder scripts under `notebooks/scratch/` that still write the old calls.

## The calls that were stale before the port (2026-12-08)

Their list of 2026-12-03 (`.claude/planning/figure_stale_calls_20261203.tsv` in their repo)
has 251 rows: calls and imports in the notebooks that their own refactor (their 0e3bcb1 and
before) had broken before the port began. On Bobby's word of 2026-12-08 the idd-figures
session rewrote them. 149 rows are in 17 notebooks and are rewritten; 4 are unused imports
of `maps.choropleth_panel`, removed with the callers above; 20 are in
`scratch/floor_squeeze_left_behind` and 78 in `.claude/scratch/LeftBehind_compare_smoke.ipynb`,
both left (below). `notebooks/` is not tracked in their repo, so this step has no commit
there.

Method, per stale cell: their mapping of old to new (`figure_work_20261203/old_to_new.md`
on their output node) names the replacement; the removed function's last source (the commit
before 0e3bcb1) says what the old figure held; the replacement is written in the current
types under the port's rules (table above); the notebook is backed up in `_before_20261208/`
and edited by exact replacement in its code cells (stored outputs untouched); a copy is
executed top to bottom into the scratch label; the stored picture, where the notebook holds
one, is compared with the new one. Three rules were applied throughout:

- A removed layout function becomes a function in the notebook's import cell that keeps the
  removed function's arguments and makes its figure from a current type on `facets` /
  `one_panel`, so the stale call changes only its function's name. Nothing was added to
  their `src/`: their refactor took the layout functions out of it. The `spec_comparison`
  notebooks `HDI_compare` and `LE_compare` share the text of these functions
  (`notebooks_fix/compare_helpers.py` in the scratch label).
- The old figure's words stay: titles, axis labels, legend names. A title the removed
  function wrote by default is passed through `title=`. An in-panel legend keeps the old
  explicit place if it had one; otherwise it is named at the corner matplotlib's automatic
  placement picks on today's values.
- No mean and no spec is chosen. `figure_indices(mean=)` gets the mean the cell itself
  names (`HDI_MEAN`; `GEOMETRIC` where the cell reads `HDI_VARIABLE`; `spec_map.mean` where
  the frame comes from the data context). A cell that names none is left. Every
  `specs.PRIMARY` line is left; the copies ran with `specs.default_spec()` in its place.

| Notebook | Rewritten | Run of the copy |
|---|---|---|
| `first_submission/HDI_in_2023_A0` | cell 22 (`signed_stack_row` to `facets(signed_stack_panel, col="group")`) | 19 of 19 executed; cell 10 fails (left, below) |
| `first_submission/HDI_trends_A0` | cell 26 (the same) | 25 of 25, no error |
| `first_submission/HDI_in_2023_A2` | cells 11 and 12 (maps to `plot_choropleth`), 14 (`strip_rows` to `facets`), 21 (pies), 22 (triangle) | 19 of 19, no error |
| `first_submission/stats/results_hdi` | cells 9, 11, 12, 21 (`figure_indices(dist)` to a notebook function on the cell's own mean) | 23 of 24; cell 23 fails (left, below) |
| `first_submission/iHDI_grid` | cell 17 (`plot_country_quadrant` to `one_panel(plot_left_behind)`) | 11 of 11, no error |
| `vignettes/composition`, `maps`, `aroc`, `aid`, `decomposition` | 2, 3, 6, 7 and 7 cells | 3 of 3, 3 of 3, 7 of 7, 10 of 10, 10 of 10; no error |
| `vignettes/linked` | 14 figure cells, 4 notebook functions | 15 of 15, no error |
| `figure_vignette` | cells 2, 20, 21, 25, 26, 30, 34, 51 | 28 of 28; cell 38 fails (the port-caused cell that waits for Bobby) |
| `spec_comparison/LeftBehind_compare_v2` | cells 0, 13, 14, 16, 17, 24 to 27; 2 notebook functions | 28 of 28, no error |
| `spec_comparison/HDI_compare` | 14 cells, 6 notebook functions | 29 of 29, no error |
| `spec_comparison/LE_compare` | 20 cells (one not on their list), 9 notebook functions | 39 of 39, no error |
| `spec_comparison/iHDI_compare` | 7 cells, 5 notebook functions | the notebook writes through `NotebookOutputs`, so only a copy with the writer replaced by a stub that does nothing was run: 36 of 37 code cells executed, no error; no output label was created |
| `scratch/spec_maps/explore_spec_maps` | cells 1, 3, 6, 7, 9, 11, 13, 15 (`load_spec_map_data` / `make_map_figures` to `dc.spec_map` and the two `spec_maps` figures) | with its output folder redirected to the scratch label: 9 of 9, no error |

Pictures: the stored pictures of the first-submission notebooks, the vignettes,
`figure_vignette` and `LE_compare` (all 29) were compared with the new ones.
`LeftBehind_compare_v2`, `HDI_compare` and `iHDI_compare` hold no stored picture for these
cells (they were failing when last saved), so their new figures were read against the
removed functions' sources. `explore_spec_maps` holds pictures of another spec, so only
its layout could be compared. The table per notebook is `notebooks_fix/results.md`; the
pictures and before/after sheets are `notebooks_fix/pictures/step7/`.

Where the new figure differs from the old one because the current type draws that way:

- Category maps (`vignettes/linked`): the categories are a segmented bar below the map, and
  there is no "no data" entry.
- The left-behind pair's map takes the current default ramp (OrRd) and draws the ocean.
- Trajectory figures: the path markers are the current type's size; the "level" panels
  have no equal aspect and no fixed limits.
- A curve over a scatter is drawn 1.5 wide; some font sizes are the layout's defaults.
- `HDI_in_2023_A2` cell 22: the triangle has a color bar (the old painter drew none).

Left, each for Bobby:

- Every `specs.PRIMARY` line (which spec a notebook reads).
- `HDI_in_2023_A0` cell 10: `figure_indices(dist)` names no mean.
- `figure_vignette` cell 38 (above).
- `results_hdi` cell 23: `wide_arith_df` is defined in no cell (not a figure call).
- `inequality_and_loss` cell 41: a data file is missing.
- `scratch/floor_squeeze_left_behind`: its analysis is stale, not only its figure calls. It
  uses `IHDI_CLIP_0_1_SPECS`, `specs.CLIP_0_1_SUFFIX`, `lbc.RULER_OF_FORM`, an older
  `lbc.unit_means_frame` signature and `forms=` grids, none of which is in their `src/`
  now, and which specs it reads is a choice.
- The markdown of the vignettes and of `figure_vignette` still describes the old calls.
- `explore_spec_maps` cells 13 and 15 write into the figure node's working slot, as before
  the rewrite; they were run only in the copy, with the folder redirected.
- Not touched: `.claude/scratch/LeftBehind_compare_smoke.ipynb` (their session's scratch
  copy) and the 10 builder scripts.

## The division of work of 2026-12-09, in their figure functions (2026-12-09)

On 2026-12-09 idd-figures moved the painters' math to helpers and what painters set on the
Axes to the cell (`ROLES.md`; `CHANGES.md`, section 2026-12-09). Bobby's go-ahead named
their figure scripts too. Their environment installs idd-figures from GitHub at a locked
commit, and the idd-figures change is not committed or pushed, so their live tree was not
edited: its figure functions would fail there until idd-figures is pushed and their lock is
upgraded. The edits are in a git worktree of their repo, `.claude/worktrees/roles_20261209`
(gitignored there), on the new branch `idd-figures-roles-20261209` cut at their 7da07bf,
uncommitted.

What broke before the edits, measured on their untouched tree with their interpreter and
this repo's working tree first on the path: of the 282 tests of `tests/lib/figures`, 45
failed and 4 files could not be imported (the removed `painters.beeswarm` and
`painters.hexbin`; `histogram_panel(value=, bins=)`; `xlabel` / `ylabel` on `lines_panel`
and `range_bars_panel`; `labels` on the two composition painters).

The edits (10 modules, 3 test files). Their figure types keep their signatures; each is a
function handed an Axes, as before, and now does itself what the painter stopped doing:

| Module | Change |
|---|---|
| `helpers.py` | new `label_axes(ax, xlabel, ylabel)`, used wherever a label went to a painter |
| `compare.py` | labels of the ECDF and of the grouped bars through `label_axes` |
| `composition.py` | new `name_corners(ax, names)`; both triangle types name the corners themselves |
| `dispersion.py` | the range-bar figure gives its two cells their values (`xlim`, `ylim`, `ylabel`, `xticks=category_ticks(...)`, the line at 1 as a second `paint`) and no longer reaches for the Axes after the grid is built |
| `levels.py` | labels through `label_axes`; the strips' noise from `helpers.scatter.jitter`; the beeswarm from `beeswarm_positions` and `scatter_panel`, with its tick names; the pies from `pie_wedges`; the long-form heatmap names its own ticks |
| `loss.py` | the hexbin from `hexbin_bins` and `polygons_panel`; new `frame_rows`, which keeps the frame matplotlib's `hexbin` gave (the rows' range widened by the axes' margins) |
| `maps.py` | the color-bar cell is `bin_legend_cell(...)` |
| `scatter.py` | the scatter matrix passes its bin count as `pair_grid(bins_kwargs=)` |
| `spec_histograms.py` | each layer from `histogram_bins` and `histogram_panel` |
| `timeseries.py` | labels through `label_axes` |

Checked in the worktree with their interpreter and `PYTHONPATH` naming the worktree's `src`
and this repo's `src` (so against the unpushed idd-figures, not the installed one): 1,511
tests pass and 7 are skipped (1,505 and 7 on their untouched tree, plus the 6 new tests);
ruff check and format clean; mypy reports nothing in their 149 source files. Every figure
their figure tests draw was hashed before (their tree, installed idd-figures) and after
(worktree, this working tree), by a pytest plugin in the scratch label
(`port_20261207/paradigm_20261209/plugin/`): 273 figures in 205 tests, all pixel-identical.
That comparison found a defect in the new `polygons_panel` here (a collection built with
`zorder=None` gets 0 where matplotlib's own collections have 1, so their zero lines came
out over the hexagons), fixed here with a test.

Their notebooks and Quarto documents were scanned, not edited: none calls an idd-figures
painter with a removed argument; they call the figure types, whose signatures are as they
were.

Not done: their figure types still set limits, ticks, labels and margins on the Axes they
are handed (29 functions take an Axes), five modules reach for an Axes after a grid is
built (`axes_by_name`), and `levels._row_radius` computes a pie's radius from the size of
the Axes inside the figure type. Under `ROLES.md` those are values of a cell and math run
with `on_axes`. That is a redesign of their figure API and of every caller in their
notebooks, for Bobby to scope.

## The no-math rule of 2026-12-10: a second round is owed in their repo (2026-12-10)

On 2026-12-10 Bobby ruled that "a painter does no math" is the hard rule and that the
caller, layout, painter order is a recommendation (`ROLES.md`). idd-figures moved what its
painters still computed to helpers the same day (`CHANGES.md`, section 2026-12-10): the
positions of bars and range bars, the stacking of areas, the place of a heatmap's cells and
the tone of its texts, the order of a line's and a path's points, the scaling of an
arrow's ends, the text beside ternary points, the cut of the disputed lines, and the
layout of a bin legend's swatches.

Their worktree branch `idd-figures-roles-20261209` was written against the forms of
2026-12-09 and has not been touched since. Eight of its modules call a painter in a form
that is now removed, and fail with a TypeError or a ValueError once their lock moves:

| Module | Calls that change |
|---|---|
| `compare.py` | `bars_panel` (`x_order`), `heatmap_panel`, `lines_panel` (`sort=False`) |
| `levels.py` | `bars_panel` (`x_order`), `areas_panel`, `heatmap_panel` (`fmt`), `lines_panel` (`sort`) |
| `loss.py` | `bars_panel` |
| `ihdi_compare.py` | `heatmap_panel` |
| `timeseries.py` | `areas_panel`, `lines_panel` |
| `dispersion.py` | `range_bars_panel`, `trajectory_panel` (`order`), `lines_panel` (`sort=False`) |
| `composition.py` | `composition_panel` (`text`, `text_where`, `text_style`), `composition_arrows_panel` |
| `maps.py` | `bin_legend_panel` |

Each is the two calls `CHANGES.md` shows (the helper, then the painter). Not done: nothing
in their repo was changed on 2026-12-10.

Later the same day Bobby ruled that arithmetic is math. idd-figures took the remaining
arithmetic out of its painters (`CHANGES.md`, section "2026-12-10, second commit"), and a
test now reads the painters' source for it. For their worktree this adds three calls to
the table above (found by reading their figure modules; nothing was written there):

| Module | Calls that change in addition |
|---|---|
| `levels.py` | `bars_panel(err_style=INTERVAL_ON_BAR)`: `capsize` is `cap_s` (`{"capsize": 2}` is `{"cap_s": 16}`); `pies_panel(max_radius=)`: the radius goes to `pie_wedges` |
| `composition.py` | `composition_arrows_panel(end=)`: `arrow_steps(frame, start, end)`, then the painter with `start=` (in place of `scale_shares` and `end=`) |

The other changes of the second commit need nothing more from them. `range_bars_panel`
and `heatmap_panel` read columns their helpers now return (`tick_left`, `tick_right`; the
four edges), so the two calls of the first table cover them. Their `corner_text` calls
pass no `pad`, their `shaded_region` text has an `anchor`, and none of their calls passes
a `zorder` to `trajectory_panel`, to `lines_panel` with a band, or to `histogram_panel`
with an outline (the pooled layer's is the default 1), so the level arguments leave their
pictures as they are.

## The second round, done in their worktree (2026-12-10)

Bobby's go-ahead of 2026-12-10 covered rewriting the worktree's modules to the current
forms, with idd-figures at bac2a0e (pushed). Before the edits, the worktree's 288 figure
tests were run with their interpreter against this repo's source: 77 failed, each on a
removed argument (`lines_panel(sort=)` 20, `bars_panel(x=)` 12, `trajectory_panel(order=)`
11, `areas_panel(value=)` 11, the heatmap's edges 6, `pies_panel(max_radius=)` 6,
`range_bars_panel(group_order=)` 5, `composition_arrows_panel(end=)` 4,
`composition_panel(text=)` 2).

The edits (7 modules, 2 test files). Their figure types keep their signatures:

| Module | Change |
|---|---|
| `loss.py` | the waterfall: `bar_positions(..., base="base")`, then `bars_panel` |
| `compare.py` | the grouped bars: `bar_positions(arrangement="grouped")`, then `bars_panel`; the ECDF passes no `sort` |
| `timeseries.py` | the bands: `stack_bands`, then `areas_panel`; the units' lines and the group's line: rows through `sort_within` (the painter's old default) |
| `composition.py` | the texts: `point_labels` on `ternary_xy(ax, rows, ...)` after each `composition_panel` call (the dots, then the crosses); the arrows: `arrow_steps(frame, start, end, total=ax.ternary_sum)`, then the painter with `start=` |
| `dispersion.py` | the paths: rows through `sort_within(rows, year, within=unit)`, and `end_col=` with `end_values=`; the background lines and the curves pass no `sort`; the range bars: `range_bar_positions` and `range_dot_positions` on one set of placing options (group order, pair offset), then `range_bars_panel` |
| `levels.py` | `series_panel(sort=)`: `sort_within` when true; the stacked bars: `bar_positions(interval=)`, then `bars_panel(interval=("interval_lo", "interval_hi"))`, with `INTERVAL_ON_BAR` `cap_s` 16; the pies: `max_radius` to `pie_wedges`; the heatmap: `heatmap_cells`, `text_tones` when values are written, then the painter with `text_color=`; the share areas: `stack_bands` |
| `spec_histograms.py` | a layer whose style has a `zorder` passes `outline_zorder`, one over it |

`ihdi_compare.py` and `linked.py` needed no edit (they failed through the figure types
above), nor did `maps.py` (it calls `bin_legend_cell`, whose arguments did not change); the
first table of the section above lists them too widely. In the tests,
`test_spec_histograms.py` asserts the outline's level and `test_composition.py` has one new
test (a text beside a dot and one beside a cross).

Checked as on 2026-12-09 (their interpreter, `PYTHONPATH` naming the worktree's `src` and
this repo's `src`; outputs under `port_20261207/paradigm_20261210/` in their scratch
label): 1,512 tests pass and 7 are skipped; ruff check and format clean; mypy reports
nothing in their 149 source files. The figures their tests draw, hashed by the plugin of
2026-12-09: the 273 figures of the 282 figure tests that exist on their main are identical
to their main on its installed idd-figures (abeae4c), and the 285 figures of the full suite
are identical to the worktree's run of 2026-12-09.

The first comparison had one figure different, which is the row of the table for
`spec_histograms.py`: with a `zorder` in a layer's style the painter used to draw the
outline one level over it and now takes `outline_zorder` (default 2). Their own styles are
not affected (the pooled layer's `zorder` is 1), but a test's style has `zorder` 2 with an
outline, whose bottom edge then fell under the axis line (228 pixels, by 1 of 255). The
sentence of the section above on `histogram_panel` holds for their styles only.

The removed default sort raises nothing, and the tests' frames are mostly in the order of
x, so nine more figures were drawn from shuffled rows on both sides (lines with background
units, the composition time series, paths with dots, lines and curves behind them, range
bars with unit dots): all identical.

One difference that no tested picture shows: without `end_years`, the end markers of a
path are on its first and last row (after the sort, its first and last year). The old
painter marked every row at the path's first or last year. The two are the same for a
frame with one row per unit and year, which is the frame the type documents.

Committed and pushed the same day on Bobby's word: their 7fcb749 on the branch
`idd-figures-roles-20261209` (15 files: the 14 changed in the two rounds and `uv.lock`,
which names idd-figures bac2a0e), with their pre-commit hooks passing. Not done: no run
against an installed bac2a0e (their `.venv` holds abeae4c; the checks above ran against
this repo's `src`, which is identical to bac2a0e), and nothing was merged into their main.

## Open points

For idd-figures:

- Closed 2026-12-08: a map cell in a grid of one's own (`map_cell`), and the order of the
  paths (`group_order`, and the rows' order as the one default).
- Closed 2026-12-08: `range_bars_panel` no longer ranks its groups (2161147).
- Closed 2026-12-08: `range_bars_panel` has no relative form and sets no limit, scale or
  tick style (650e667).
- Closed 2026-12-08: the four other old exceptions (`lines_panel` 456d804,
  `composition_panel` 6ae2da3, `scatter_panel` d104bd8, `beeswarm_panel` f50d1de).
- Closed 2026-12-10: no painter computes what it draws. The counts of `histogram_panel`
  and `hexbin_panel` went to helpers on 2026-12-09 and the rest on 2026-12-10 (Bobby's
  ruling of that day: "a painter does no math" is a hard rule). The arithmetic that was
  left in the painters (a tick's two ends, a marker size from a radius, a level one over
  another) went the same day, after his ruling that arithmetic is math;
  `tests/lib/painters/test_no_arithmetic.py` keeps it out.
- `bars_panel` with an interval calls `interval_bars` for every hue level, also for a level
  whose ends are all missing: an empty layer, nothing drawn. It could skip the call.
- Closed 2026-12-08: `facet_grid` takes each panel's scale from a function of the panel
  (abeae4c), for a grid with one log panel.
- Closed 2026-12-08: `CHANGES.md` lists what a consumer has to act on when it moves its
  lock. The other consumer repos (idd-forecast-malaria, idd-forecast-mbp, idd-tc-mortality)
  were told on 2026-12-09, by a note in each one's `inbox/` that points to it.

For Bobby, in their repo:

- Closed 2026-12-08: the removal above (their 0347c71).
- The callers: the port's part is fixed (section above) except `figure_vignette` cell 38,
  which needs Bobby's choice. The calls that were stale before the port are rewritten in 17
  notebooks (section above, with the list of what is left for Bobby).
- The 10 builder scripts under `notebooks/scratch/` still write the old calls.
- Two oddities of the old triangle kept exactly (under composition.py).
- Type 12 raises where a unit has no row at some year, and types 12 and 31 where a share is
  missing or negative (`areas_panel`'s contract: a stack with a hole has no defined shape).
  The old painters drew such a frame as given. No driver case has one.
- 2026-12-09: the worktree branch `idd-figures-roles-20261209` (section above) is to be
  merged after idd-figures is pushed and their lock is upgraded (`uv lock --upgrade-package
  idd-figures`), then re-checked against the installed package.
- 2026-12-10: before that merge the branch needs the second round set out in the section
  above (eight modules), since idd-figures' painters changed again that day.
- 2026-12-10, later: the second round is done and the branch is committed and pushed
  (their 7fcb749, with the lock at bac2a0e; section "The second round, done in their
  worktree"). Left for Bobby's word: the merge into their main, the sync of their `.venv`
  and the re-check against the installed package.
