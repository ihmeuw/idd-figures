---
from_repo: idd-forecast-malaria
date: 2026-09-04
slug: gaps-met-porting-manuscript-figures
category: feature-request
priority: medium
---

## Summary
While rewriting the malaria manuscript's 66 figure panels on idd-figures
(maps, weighted covariate series, burden line grids, amenable-burden series),
these capabilities were missing and were filled locally in the consumer. Each
is a candidate for the library so the local copies can be deleted; the first
item is a typing blocker every strict consumer will hit.

## Context
idd-forecast-malaria `src/idd_forecast_malaria/figures/{maps,covariate_series,
burden_series,amenable}.py`, built on idd-figures at commit 644592c (2026-09-04),
reproducing idd-forecast-mbp's first-submission figures. Design notes with the
exact local implementations: that repo's `.claude/step4-notes-*.md`.

## Details
1. **Annotations vs `py.typed`.** The package ships `py.typed` but `layouts/grids.py`
   (`grid`, `cell`, `paint`, `label`, `legend`, `panel_grid`), `layouts/maps.py`
   (`map_panel`, `map_cell_painter`), `painters/lines.py` (`lines_panel`),
   `colors.binned_colormap`, `bins.map_bin_labels`, `bins.clip_to_bins`,
   `numbers.get_multiplier`, `numbers.shared_scale` carry no annotations, so
   mypy `--strict` rejects every call (`no-untyped-call`). Consumers need
   `untyped_calls_exclude = ["idd_figures"]` or per-call ignores. Annotating
   the public entry points (or dropping `py.typed` until then) removes that.
2. **`panel_grid` registry.** Axes are returned as the dynamic attribute
   `fig.axes_by_name`, invisible to type checkers; a typed return
   (`(fig, registry)` or a Figure subclass) would let typed callers use it.
3. **`grids.legend`** only supports `loc="center"`; a vertical alignment or
   padding option would remove the spacer rows consumers add above legends.
4. **Diverging colormap sampling** (`colors.binned_colormap(diverging=True,
   remove_middle=True)`) with an odd bin count samples n+1 colours and drops two;
   the legacy maps sampled n+2 and dropped three. A `legacy_sampling` (or
   `n_extra`) knob would reproduce old figures exactly. Also `force_white_zero`
   with an even count raises where the legacy code produced an asymmetric
   ramp — fine, but worth documenting.
5. **`clip_neg` / `clip_pos`** for bins: drop every negative (positive) edge but
   the outermost, with their colours (the GDP percent-change map needs it);
   implemented locally as `clip_negative_bins`.
6. **Panel letter at the figure corner** (title row, not the map axes):
   `map_panel` places `panel_letter` in map-axes fractions; a figure-fraction
   option (0.02, 0.98 as the legacy figures) is emulated with a computed
   `letter_style` that depends on the row heights.
7. **Title / legend-title vertical anchors** in `map_panel` (the legacy figures
   used 0.4 and 0.7 of their rows; the library centres both).
8. **Offline maps**: `map_panel(ocean=...)` takes a bool; a documented
   `ocean="fill"` path through `map_panel`/`map_facet` would help cluster nodes
   without Natural Earth access.
9. **`lines_panel`**: (a) an option to shade the area between each line and a
   baseline with zero-crossing interpolation (`fill_to=0`); (b) a `zorder`
   knob; (c) a way to suppress `ax.margins(x=0.01)` when the caller sets
   explicit limits.
10. **Axis-finishing helpers**: symmetric limits about zero snapped to locator
    ticks (`symmetric_limits`), "snap y limits to the outer automatic ticks",
    "integer ticks from zero" (the legacy `fix_ticks` ladder), `{1,2,5}×10^k`
    log tick candidates bracketing the data (`log_ticks`).
11. **Table legend (style × hue)**: rows = line style (e.g. weighting), columns
    = colour (e.g. scenario), with headers, drawn on an off axes
    (`weighting_legend` locally). General enough for any two-factor legend.
12. **Panel letter helper** at a figure-fraction position — trivial, but every
    panel module writes it.

## Suggested fix (optional)
Items 1–3 first (they affect every consumer); 4–8 are map fidelity knobs;
9–12 are small painters/helpers whose local versions can be lifted from the
notes above.
