"""Tidy-frame helpers shared by painters and layouts."""

from __future__ import annotations

__all__ = ["flagged", "level_order", "panel_slice"]


def flagged(df, column):
    """The rows of ``df`` whose boolean ``column`` is true.

    A missing flag counts as false (``astype(bool)`` would read NaN as true).
    """
    flags = df[column].astype("boolean").fillna(False).to_numpy(dtype=bool)  # noqa: FBT003
    return df[flags]


def level_order(values, order=None):
    """The levels of a column in the order they are drawn, laid out and listed.

    ``order`` as given; when None, each level where it first appears in the rows
    (a missing value is not a level). This is the one rule for every painter and
    layout that has to put series, groups, categories or facets in an order:
    nothing is sorted, and a categorical column's declared levels are not
    consulted. A caller who wants another order sorts the frame or passes it.
    """
    if order is not None:
        return list(order)
    return list(dict.fromkeys(values.dropna()))


def panel_slice(df, selection):
    """Filter a tidy DataFrame to one panel by a ``{column: value | list}`` map.

    Scalar values match by equality; list/tuple/set values match by membership.
    An empty selection returns the frame unchanged.
    """
    mask = None
    for col, val in selection.items():
        m = df[col].isin(list(val)) if isinstance(val, (list, tuple, set)) else df[col] == val
        mask = m if mask is None else (mask & m)
    return df if mask is None else df[mask]
