"""Scatter helpers: positions moved before the dots are drawn."""

from __future__ import annotations

import numpy as np

__all__ = ["jitter"]


def jitter(df, widths, *, seed=0):
    """The rows with uniform noise added to chosen columns.

    Does: moves each row's value by a draw from the uniform distribution on
    ``[-width, +width]``, so that dots at one position (a category's strip) do
    not lie on each other.

    Takes: ``df``, one row per dot. ``widths`` maps a column's name to the
    half-width of its noise in that column's units (``{"slot": 0.2}``; two
    entries move both coordinates). ``seed`` fixes the draw; the columns are
    drawn in the order ``widths`` lists them.

    Returns: a copy of ``df`` with those columns moved, the other columns and
    the row order as they were.

    Recommended in: the caller.
    """
    rng = np.random.default_rng(seed)
    moved = {
        column: df[column] + rng.uniform(-width, width, len(df))
        for column, width in widths.items()
        if width
    }
    return df.assign(**moved)
