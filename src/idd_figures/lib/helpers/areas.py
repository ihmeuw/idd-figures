"""Area helper: where each band of a stack starts and ends."""

from __future__ import annotations

import numpy as np
import pandas as pd

from idd_figures.lib.frames import level_order

__all__ = ["stack_bands"]


def _one_stack(rows, *, x, value, hue, hue_order):
    """One stack's rows in drawing order with ``bottom`` and ``top``.

    Every series needs exactly one row at every x: a stack with a hole has no
    defined shape, so a missing or repeated row raises.
    """
    order = level_order(rows[hue], hue_order)
    rows = rows[rows[hue].isin(order)]
    xs, row_at = np.unique(rows[x].to_numpy(), return_inverse=True)
    column_at = pd.Index(order).get_indexer(rows[hue])
    shape = (len(xs), len(order))
    seen = np.zeros(shape, dtype=int)
    np.add.at(seen, (row_at, column_at), 1)
    if (seen != 1).any():
        at, k = np.argwhere(seen != 1)[0]
        msg = (
            f"series {order[k]!r} has {seen[at, k]} rows at {x}={xs[at]!r}; a stack needs "
            "exactly one row per series and x (give an absent part the value 0; for the "
            "panels of a facet, name their columns in by=)"
        )
        raise ValueError(msg)
    heights = np.full(shape, np.nan)
    heights[row_at, column_at] = rows[value].to_numpy(dtype="float64")
    if not (heights >= 0).all():  # also catches NaN
        msg = f"{value!r} holds a missing or negative value; bands stack heights of zero or more"
        raise ValueError(msg)
    tops = np.cumsum(heights, axis=1)
    bottoms = tops - heights
    which = np.empty(shape, dtype=int)  # the row that holds each (x, series)
    which[row_at, column_at] = np.arange(len(rows))
    # series by series, each in the order of x
    return rows.iloc[which.T.ravel()].assign(bottom=bottoms.T.ravel(), top=tops.T.ravel())


def stack_bands(df, *, x, value, hue, hue_order=None, by=None):
    """The bands of a stacked-area chart: each row with its band's bottom and top.

    Does: stacks the series from zero in their order: a band's bottom at an x is
    the sum of the heights of the series before it, its top that sum plus its
    own height.

    Takes: ``df``, tidy: one row per ``hue`` value and ``x`` value with the
    band's height in ``value`` (zero or more). The series stack in ``hue_order``
    (their first appearance in the rows when None; a series not listed is left
    out). Every series needs exactly one row at every x; anything else raises.
    Shares that fill 0 to 1 are the caller's division before this. ``by`` names
    one or more columns whose groups are stacked separately (the panels of a
    facet).

    Returns: the rows that are drawn, with ``bottom`` and ``top``, in drawing
    order: series by series, each in the order of ``x``. This is what
    :func:`idd_figures.lib.painters.areas.areas_panel` draws.

    Recommended in: the caller.
    """
    options = {"x": x, "value": value, "hue": hue, "hue_order": hue_order}
    if by is None:
        return _one_stack(df, **options)
    keys = [by] if isinstance(by, str) else list(by)
    parts = [_one_stack(rows, **options) for _, rows in df.groupby(keys, sort=False)]
    if not parts:
        return df.iloc[:0].assign(
            bottom=np.array([], dtype="float64"), top=np.array([], dtype="float64")
        )
    return pd.concat(parts)
