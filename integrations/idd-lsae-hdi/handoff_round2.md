---
kind: handoff
to: idd-lsae-hdi Claude Code session
from: idd-figures (Bobby delivers this)
date: 2026-12-07
round: 2 (the non-map figures and the plotly page)
gate: section 2 is answered and Bobby has said the answers passed BEFORE any file in
  idd-lsae-hdi changes
---

> **Superseded 2026-12-07, never delivered.** Bobby decided that the idd-figures session ports
> idd-lsae-hdi's figure functions itself (idd-figures `.claude/DECISIONS.md`, 2026-12-07). This
> file describes the library before the painter fixes of that evening (tick style, limits,
> text and intervals as separate calls). Kept for the record; `ledger.md` is current.

# idd-lsae-hdi on idd-figures, round 2: work order

Your two notes of 2026-12-07 asked idd-figures for painters and painter options. Bobby
ruled on them (idd-figures `.claude/DECISIONS.md`, 2026-12-07, "Scope of the idd-lsae-hdi
painter request" and "The plotly path explorer is in scope"):
idd-figures must be able to make all your figures with its own approaches; where the
difference between your code and ours is that yours breaks a written standard, yours
changes; the plotly page is in scope.

The idd-figures side of that is built. This order is your side: your figure functions call
idd-figures' painters and layouts, the drawing and layout code in your local
`lib/figures/painters/` and `lib/figures/layouts/` is removed, and the practices in the
ledger's section 7 change. The order changes how your figures are drawn. It does not change
what any figure shows.

## 1. Orient: read these first, in this order

All four are in the idd-figures checkout. Reading them is covered by this order; nothing is
written or run in that repo.

1. `integrations/idd-lsae-hdi/ledger.md`, the whole file. It is the mapping: each thing
   your figure code calls that idd-figures did not have at 50470f9, and what it is now (an
   option, a painter, a composition of existing painters, a helper, a layout function),
   what changes on your side (section 7) and what stays yours (section 8).
2. `.claude/DECISIONS.md`, these entries only:
   - 2026-07-01 "Painter/layout convention is the library's core contract"
   - 2026-07-01 "Explicit GridSpec geometry"
   - 2026-08-02 "No automatic anything (layout)" and its amendment of the same date
   - 2026-08-02 "Colorbars/legends are grid cells"
   - 2026-12-07 "Scope of the idd-lsae-hdi painter request (Bobby's ruling)"
   - 2026-12-07 "The plotly path explorer is in scope (Bobby reverses the skip)"
3. The docstrings of what you will call. In `src/idd_figures/lib/painters/`: `layers.py`,
   `annotations.py`, `bars.py`, `histogram.py`, `areas.py`, `pies.py`, `heatmap.py`,
   `hexbin.py`. In `src/idd_figures/lib/layouts/grids.py`: `inset`, `grid_span`,
   `inch_grid`, `banded_grid`, `facet_grid`, `pair_grid`. And
   `src/idd_figures/lib/interactive/trajectory.py`.
4. Two test files, as worked examples: `tests/lib/painters/test_bars.py`
   (`test_a_waterfall_is_bars_with_a_base_column`) and
   `tests/lib/layouts/test_grid_bands.py`.

## 2. Before any change: the ledger check and three questions

Change no file in idd-lsae-hdi until Bobby says your answers passed. Give the answers as
the final text of your turn, with no tool call after them: text written in the middle of a
turn may never be shown to Bobby. A wrong answer means read again, not proceed.

**A. The ledger check.** The ledger was made by parsing your working tree (source files
dated 2026-12-03); nothing of yours was run. List every painter, keyword argument, layout
function and helper that your figure code calls today and that the ledger does not account
for. "Your figure code" is `src/idd_lsae_hdi/lib/figures/*.py`,
`lib/figures/layouts/grids.py`, and anything else that imports from
`lib/figures/painters/` or `lib/figures/layouts/`. For each item give the file and line
and what it draws. If there is none, say how you checked. Items in the ledger's section 8
are accounted for.

**B. Three questions**, each answered in your own words.

1. When this work is done, what is left in `lib/figures/painters/` and
   `lib/figures/layouts/`, and where did everything else go? Use the painters
   `dumbbell_panel` (`painters/dots.py`) and `waterfall_panel` (`painters/bars.py`) as
   your two examples.
2. `levels.py`, `scatter.py`, `loss.py` and `composition.py` draw color bars with
   `ax.figure.colorbar(..., ax=ax)`, and `layouts/grids.py` sizes figures with
   `_fit_to_content`. After the change, where is a color bar drawn and what is its
   mappable built from? And what do you do when a legend of three lines does not fit its
   band?
3. `histogram_panel(median=True)` and `stacked_area_panel(normalize=True)` have no
   counterpart in idd-figures. Where does each computation live after the swap, and what
   does this order let you change about which median is drawn or how the shares are
   normalized?

## 3. What you need to know

- **A painter draws marks on the Axes it is given and returns it.** It makes no Figure,
  saves nothing, and takes no `legend=`, `ref_lines=`, `logx=` or `logy=`. A legend and
  reference lines are separate calls on the same Axes: `axes_legend(ax, loc=...)` with a
  named `loc` (`"best"` raises), `reference_lines`, `corner_text`.
- **The axis scale belongs to the cell, not the painter.** `cell(..., xscale="log")`,
  `facet_grid(..., xscale="log")`, or `ax.set_xscale` by whoever makes the Axes, before
  the painter is called. A painter never sets a scale; `histogram_panel` and
  `hexbin_panel` read it and bin evenly in log space.
- **A grid cell holds one painter call.** A panel that needs several is one `layers_panel`
  cell: `paint(layers_panel, df, layers=[(painter, kwargs), ...])`. The composition is
  configuration in your figure function.
- **A wrapper is fine where you draw the same combination often.** It is a local function
  made of calls to idd-figures painters, with no drawing code of its own (`ax.plot`,
  `ax.bar`, patches) and no scale set inside it. A one-off combination is written where
  it is used.
- **Frames are tidy.** The new painters take one row per mark (`x`, `value`, `hue`), as
  `lines_panel` does. Where yours took a wide frame (one column per part), the figure
  function melts it.
- **Sizes are declared, never measured.** Panels, bands and margins are given in inches
  (`inch_grid`, `banded_grid`, `facet_grid(panel=...)`, `margins_in`). Nothing grows a
  figure from what was drawn. When something does not fit, you look at the render and
  change the declared number.
- **Color bars and shared legends are grid cells**, built from the same `norm` and `cmap`
  objects the painter was given.
- **What must not change:** every value drawn, every category and its order, every color
  assignment and label, and which figures exist. Any statistic a local painter computes
  today (a median, a normalization, a clip count) is computed the same way after the swap,
  in the figure function. If a figure cannot show what it shows today with what
  idd-figures has, stop and report it to Bobby. Do not decide it yourself.
- **What will differ in appearance** and is expected: heatmap cells take the shape of
  their cell (no equal aspect) and their text is black or white by the cell's luminance;
  pies are sized in points at data positions; legend and color-bar bands have the size you
  declare; figure sizes are the ones you declare; `facet_grid` orders facets by sorted
  value unless you pass the order.

## 4. The task

**Prerequisites. They are Bobby's to do; confirm both with him before step 1.**

- P1. Your current figure layer is committed. Today `lib/figures/painters/`,
  `lib/figures/layouts/`, `aid_explorer.py`, `schematic.py` and their tests are untracked
  and most tracked figure modules are modified. Without a commit there is no baseline to
  compare against and nothing to roll back to.
- P2. idd-figures `main` on GitHub contains the commit that adds this file. Your lock is at
  50470f9, which has none of this.

**Steps.**

1. **Baseline.** With the lock still at 50470f9, run every figure driver you have, with
   the arguments it is run with today, and keep the outputs as the baseline in a
   `scratch/<label>/` directory of your output node (not in the repo, not in `/tmp`). List
   the drivers and the files they wrote.
2. **Upgrade, then look before changing anything.** `uv lock --upgrade-package
   idd-figures`, sync the way your CLAUDE.md says, run your tests and render again. Three
   behaviors of code that existed at 50470f9 changed (ledger section 1:
   `composition_panel` with `gridlines=False`, `range_bars_panel` without a `group_name`
   column, the beeswarm's point alignment). Report every test and figure that differs from the
   baseline at this step, before any swap.
3. **Swap one figure module at a time** (`levels.py`, then the next). For each module:
   its imports come from `idd_figures`, as the ledger maps them; the section-7 changes that
   apply to it are made in the same step; its tests test the figure function (the
   painters' own tests live in idd-figures); its figures are rendered and set beside the
   baseline. One module per commit, and every driver still runs after each.
4. **The plotly page.** `plot_aid_explorer` becomes a call to
   `idd_figures.lib.interactive.trajectory.trajectory_explorer`, with your columns, path
   names, hover columns, tooltip names, rounding, axis titles and size passed as arguments
   (ledger section 6 lists the differences). `write_aid_explorer` stays yours for now and
   passes `post_script=HOVER_SCRIPT` from that module. plotly comes from your `analysis`
   group as it does today. Compare the page with today's: the same traces, the same
   tooltip text, the highlight on hover.
5. **STOP: removal gate.** When no drawing or layout code is left in
   `lib/figures/painters/` or `lib/figures/layouts/` except what section 8 keeps, show
   Bobby the files and tests you would delete, the wrappers you would keep, and the
   renders beside the baseline. Delete only after he signs off.
6. **Report.** For each figure: does it show what the baseline shows (yes or no), and what
   differs in appearance. Then anything you could not express with idd-figures.

**Rules for the whole task.**

- Something idd-figures lacks comes back as a note for its inbox, through Bobby. It does
  not become a local painter with drawing code of its own, or a change to idd-figures.
- No module re-exports idd-figures names. A figure function, or a wrapper, imports a
  painter from where it lives in `idd_figures`.
- An item the ledger marks "Claude's call" is Bobby's to overrule. If he overrules one,
  that part of this order changes; ask him, do not work around it.

## 5. Limits of this order

- None of your figures has been drawn with these painters. Each painter is tested in
  idd-figures on small frames and was rendered there for review. Your call sites were
  read, not run.
- The ledger describes your tree as it was parsed. The check in section 2A is the guard
  against what it missed or what changed since.
- Pixel equality with today's figures is not expected and is not the acceptance test.
  Showing the same content is, and Bobby reviews the renders side by side.
- Not built in idd-figures: a writer for the plotly page (its interface waits for Bobby);
  label placement that avoids overlaps (`point_labels` uses a fixed offset);
  `legend_handles="panels"` (no call in your `src` uses it).
- The map figures of round 1 are outside this order, except the `missing_style` and
  `preview` rows of the ledger's section 1.
