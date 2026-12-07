"""Tidy-frame helpers shared by painters and layouts."""

from __future__ import annotations

__all__ = ["flagged", "panel_slice"]


def flagged(df, column):
    """The rows of ``df`` whose boolean ``column`` is true.

    A missing flag counts as false (``astype(bool)`` would read NaN as true).
    """
    flags = df[column].astype("boolean").fillna(False).to_numpy(dtype=bool)  # noqa: FBT003
    return df[flags]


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
