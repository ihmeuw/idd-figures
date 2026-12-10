"""Order helper: rows put in the order a line or a path is drawn in."""

from __future__ import annotations

import pandas as pd

__all__ = ["sort_within"]


def sort_within(df, by, *, within=None):
    """The rows sorted along each line or path, the lines in the order they first appear.

    Does: sorts the rows by ``by`` inside each level of ``within``. The levels
    themselves are not sorted: they come in the order they first appear in
    ``df``, which is the order the painters draw series in and list them in a
    legend.

    Takes: ``df``, one row per point. ``by`` names the column (or columns) that
    order the points of one line or path: the x of a line, the year of a
    trajectory. ``within`` names the column (or columns) that say which line a
    row belongs to (the ``hue`` of ``lines_panel``, the ``group`` of
    ``trajectory_panel``, and a facet's columns); None sorts the whole frame.

    Returns: the same rows, level by level, each level's rows in the order of
    ``by`` (rows that tie keep their order).

    Recommended in: the caller.
    """
    keys = list(by) if isinstance(by, (list, tuple)) else [by]
    if within is None:
        return df.sort_values(keys, kind="stable")
    levels = list(within) if isinstance(within, (list, tuple)) else [within]
    rank = df.groupby(levels, sort=False, dropna=False).ngroup()
    # positional frame (integer column names), so no name of df's can clash with the rank
    table = pd.concat(
        [rank.reset_index(drop=True), *(df[key].reset_index(drop=True) for key in keys)],
        axis=1,
        ignore_index=True,
    )
    in_order = table.sort_values(list(table.columns), kind="stable").index.to_numpy()
    return df.iloc[in_order]
