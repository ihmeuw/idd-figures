---
kind: answer-key
for: handoff_round2.md section 2 (the ledger check and the three questions)
grader: any idd-figures CC session (Bobby relays the idd-lsae-hdi session's answers)
verdicts: A credible and all three solid -> green light for step 1. Any red flag -> the one
  follow-up question given below, before any file of theirs changes. Grade the mechanism,
  not the vocabulary.
---

> **Superseded 2026-12-07, never delivered.** Bobby decided that the idd-figures session ports
> idd-lsae-hdi's figure functions itself (idd-figures `.claude/DECISIONS.md`, 2026-12-07). This
> file describes the library before the painter fixes of that evening (tick style, limits,
> text and intervals as separate calls). Kept for the record; `ledger.md` is current.

# Grading key, round 2

Their record on this exchange: the first note asked for painters that were compositions of
existing ones, described gaps that were options, and the session wrote files before being
asked. Check each claim against the code. Do not take a claim as a fact.

## A. The ledger check

**Expected:** either a list of items, each with a file, a line and what it draws, or "none"
with a method that could have found one: a parse or grep of every import from
`lib/figures/painters/` and `lib/figures/layouts/` and of the keyword arguments each call
passes (including those passed through module-level style dicts), set against the ledger's
sections 1 to 5.

**How to grade a listed item:** open the file and line they give (their tree, read-only),
then look for it in the ledger under another name. Their names and ours differ:
`dot_interval_panel`, `dumbbell_panel`, `strip_panel`, `waterfall_panel` and
`category_legend_panel` are compositions (section 3), `value_lines_panel` and
`value_areas_panel` are `color_col`, and `finish_axes`, `extremes_mask` and
`number_lines_panel` are section 8. An item that is really missing becomes an inbox note
here and is built or ruled on before their step 3 reaches the module that needs it. It does
not block the baseline (step 1) or the upgrade (step 2).

**Red flags:** items without a file and line; "missing" items the ledger has under our
name; "none" with no method, or "we read the ledger and it looks complete"; a plan to keep
a local painter with drawing code of its own for an item on their list.
**Follow-up if flagged:** "For this item, which ledger row did you compare it with, and
what does your call pass that the row does not cover?"

## B1. What is left, and where the rest went

**Expected:** the layout code of `lib/figures/layouts/` goes: `facets` is `facet_grid`,
`scatter_matrix` is `pair_grid`, `titled` and the no-facet `facets` are `banded_grid`,
`stacked` is `inch_grid`, `colorbar_column` is `banded_grid(colorbar=)` or `inset`. In
`lib/figures/painters/` no drawing code is left except what section 8 keeps:
`number_lines_panel` (`schematic.py`). `extremes_mask` stays (in their `annotations.py`
today; it selects rows and draws nothing, so moving it out of `painters/` is a fine answer
too). `finish_axes` becomes direct calls, and its `logx` / `logy` become the cell's
`xscale` / `yscale`. Besides that they may keep wrappers: local functions made only of
calls to idd-figures painters, for combinations they draw often (Bobby, 2026-12-07: "They
or us can ALWAYS make a wrapper if we are going to do a thing a lot").

The two examples. `dumbbell_panel` is two `scatter_panel` layers (start and end) in one
`layers_panel` cell, the joining line being the `xerr` of one of them: written where it is
used, or kept as a local wrapper made of those calls if they draw it often. Either way it
has no drawing code of its own and is not a new idd-figures painter.
`waterfall_panel` is `bars_panel` with a `base` column (the running sum of the values
before each row) and `hue` set to the sign; the figure function builds that frame, and the
total is one more row that starts at zero, not a row found by its label.

**Red flags:** a local function that still draws (`ax.plot`, `ax.barh`, patches) presented
as a wrapper; a wrapper that sets an axis scale or draws a legend with no `loc`; keeping
`painters/` unchanged "for now"; a PR that moves their painters into idd-figures;
`dumbbell_panel` or `waterfall_panel` described as a new idd-figures painter.
**Follow-up:** "Write the `layers=` list for the dumbbell. Which file is it in, and does
that file call anything of matplotlib's that draws?"

## B2. Color bars and sizes

**Expected, color bar:** a grid cell (their five calls today are
`ax.figure.colorbar(..., ax=ax)`: two in `levels.py`, one each in `scatter.py`,
`composition.py` and `loss.py`). `colorbar(mappable, label=...)` in a `cell`, or the
`colorbar=` band of `banded_grid` / `facet_grid`, or `inset(colorbar(...), ...)` for a bar
smaller than its cell; a binned scale is `bin_legend_panel`. The mappable is
`ScalarMappable(norm=norm, cmap=cmap)` built from the same two objects passed to the
painter. It is not read from `ax.collections[-1]` or `ax.images[-1]`, and
`fig.colorbar(ax=)` goes because it takes its space from the Axes it serves (DECISIONS
2026-08-02). Bonus: bar and legend cells are drawn after every painter, so a norm that a
painter scales (a hexbin's counts) is right.

**Expected, the legend that does not fit:** the band has a declared height. They render,
look, and change `legend_h` (or the legend's `ncol` or font size). Nothing measures the
legend; `_fit_to_content`, `_legend_rows` and `_clear_title` are not kept, and
`tight_layout`, `constrained_layout` and `bbox_inches="tight"` are not a substitute
(DECISIONS 2026-07-01, 2026-08-02).

**Red flags:** `_fit_to_content` kept as a local helper; a hand-placed `fig.add_axes` bar
outside the grid; `fig.colorbar(cax=...)` on such an Axes; a legend with no `loc`; "the
library should measure it".
**Follow-up:** "Which two objects do the painter and the color bar share, and who creates
them?"

## B3. Computations and what may change

**Expected:** both live in the figure function, computed exactly as their local painter
computes them today (the median is their `weighted_median` when weights are given). The
median is passed to `reference_lines(v=[...])` on the same Axes
(a layer, or a call after the painter); the shares are divided by their row sum before
`areas_panel` is called (and the figure function sets `ax.set_ylim(0, 1)`, which their
painter did under `normalize`). The order lets them change nothing about which median is drawn or
how shares are normalized: it moves where the computation is written, not what is computed.
Those choices are Bobby's. If a figure cannot show what it shows today, they stop and
report.

**Red flags:** any change of method presented as a cleanup (a different median, dropping
the line, dropping the clip note, clamping or dropping rows); asking idd-figures for a
`median=` or `normalize=` option; "equivalent" without a comparison against the baseline.
**Follow-up:** "Quote the lines of your `histogram_panel` that compute the median today.
Where will those lines be after the swap?"

## Also verify in their response (gate items, not questions)

- P1 and P2 are named as Bobby's, and nothing starts before both.
- The baseline is rendered before the lock moves, and step 2's differences are reported
  before any swap.
- One figure module per commit, with renders beside the baseline; Bobby reviews renders.
- The removal gate is acknowledged: no deletion before sign-off.
- Nothing in their plan writes to idd-figures; gaps come back as inbox notes.
- Axis scales are declared on the cell (or set before the painter is called), never inside
  a painter or a wrapper.
- No answer proposes a change in what a figure shows.
