# painters

A painter is handed an existing Axes and rows of data. It adds marks to that Axes and
returns it.

## The contract

- **A painter does no math.** Its code holds no arithmetic (`+`, `-`, `*`, `/`, `**`) and
  no call that reduces or reorders numbers (a sum, a mean, a minimum, a rounding, a sort).
  Every position, length, size, angle, count and order a mark shows arrives in the rows
  and arguments, in the form the matplotlib call takes. The math is done before the
  painter is called, with a helper (`../helpers/`).
- **It sets nothing on the Axes:** no labels, ticks, limits or scale. Those are values the
  caller gives the layout's cell.
- **No Figure and no IO.**
- What a painter may do with what it is handed: pass values to matplotlib as given, select
  rows and look up style, and compare in order to refuse rows that break its data
  contract. A place given in fractions of the Axes, or of a rectangle the painter draws,
  is such a value: matplotlib has those coordinates.

In the source repo, `tests/lib/painters/test_no_arithmetic.py` reads the painters' source
and fails on an arithmetic operator or on such a call.

The `plot_*` functions in these modules (`plot_lines`, `plot_scatter`, `plot_range_bars`,
`plot_trajectory`) are callers: they make a whole figure and run the helpers. The contract
is not about them.

## What is here

- One module per kind of mark: lines, scatter, bars, areas, histogram, heatmap, polygons,
  pies, trajectory, composition (ternary) and maps.
- `legend.py`: a bin legend drawn as a panel of its own.
- `annotations.py`: marks drawn over a panel's data (reference lines, a shaded region,
  intervals, texts beside points, a corner text, a panel's letter, a legend). Each is a
  separate painter call on the same Axes.
- `layers.py`: several painter calls on one Axes, as one painter.

## More

`ROLES.md` at the root of the source repo (not installed): the sections "The rule: a
painter does no math" and "Painters", which lists each painter with the math it needs, its
helper, the rows it takes and what its Axes needs.
