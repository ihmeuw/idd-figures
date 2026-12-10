"""Pie helper: where each wedge of each pie starts, how far it sweeps and how large it is."""

from __future__ import annotations

import numpy as np
import pandas as pd

from idd_figures.lib.frames import level_order

__all__ = ["pie_wedges"]

_SCALES = ("radius", "area")
_FULL_TURN = 360.0


def _shares(weights):
    """Each wedge's share of a full turn; equal shares when the weights sum to zero.

    A missing weight counts as zero.
    """
    weights = np.nan_to_num(weights)
    if weights.sum() <= 0:
        return np.full(len(weights), 1.0 / max(len(weights), 1))
    return weights / weights.sum()


def pie_wedges(
    df,
    *,
    x,
    hue,
    y=None,
    angle=None,
    radius=None,
    hue_order=None,
    full_value=None,
    scale="radius",
    start_angle=90.0,
):
    """The wedges of one pie per position: each row's start angle, sweep and size.

    Does: turns the values of a pie's wedges into angles, and a value per wedge
    or per pie into a fraction of the full radius.

    Takes: ``df``, tidy, one row per wedge. The rows that share an ``x`` (and
    ``y``) are one pie. The wedges run clockwise from ``start_angle`` (degrees;
    90 is the top) in ``hue_order`` (their first appearance in the rows when
    None; a value not listed is left out). Angles: a wedge sweeps its ``angle``
    value's share of its pie's sum; with ``angle=None`` every wedge of a pie has
    the same sweep, and so has a pie whose angles sum to zero. Sizes: with
    ``radius=None`` every wedge is 1, the full radius. Otherwise ``radius`` names
    a column and a wedge's size is its value over ``full_value`` (the column's
    largest value when None); with ``scale="area"`` the square root of that
    ratio, so that the wedge's area carries the value. A value per pie (its
    total) sizes whole pies; a value per wedge gives each wedge its own radius.

    Returns: the rows of the wedges, pie after pie in the order the pies first
    appear and in wedge order within a pie, with three columns added: ``start``
    (degrees, where the wedge begins), ``sweep`` (degrees, clockwise from there)
    and ``size`` (the fraction of the full radius). This is what
    :func:`idd_figures.lib.painters.pies.pies_panel` draws.

    Recommended in: the caller.
    """
    if scale not in _SCALES:
        msg = f"scale must be one of {_SCALES}, got {scale!r}"
        raise ValueError(msg)
    order = level_order(df[hue], hue_order)
    rank = {key: k for k, key in enumerate(order)}
    rows = df[df[hue].isin(order)]
    full = full_value
    if radius is not None and full is None:
        full = float(np.nanmax(rows[radius].to_numpy(dtype="float64"))) if len(rows) else 1.0
    pies = []
    for _position, pie in rows.groupby([x] if y is None else [x, y], sort=False):
        wedges = pie.sort_values(hue, key=lambda keys: keys.map(rank), kind="stable")
        weights = np.ones(len(wedges)) if angle is None else wedges[angle].to_numpy(dtype="float64")
        sweeps = _FULL_TURN * _shares(weights)
        sizes = np.ones(len(wedges))
        if radius is not None:
            sizes = wedges[radius].to_numpy(dtype="float64") / full
            sizes = np.sqrt(sizes) if scale == "area" else sizes
        before = np.concatenate([[0.0], np.cumsum(sweeps)[:-1]])
        pies.append(wedges.assign(start=start_angle - before, sweep=sweeps, size=sizes))
    if not pies:
        nothing = pd.Series(dtype="float64")
        return rows.assign(start=nothing, sweep=nothing, size=nothing)
    return pd.concat(pies, ignore_index=True)
