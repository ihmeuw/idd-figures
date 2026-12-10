"""Pie helper: the two angles of each wedge of each pie, and how large it is drawn."""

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
    max_radius=20.0,
):
    """The wedges of one pie per position: each row's two angles and its size.

    Does: turns the values of a pie's wedges into angles, and a value per wedge
    or per pie into a fraction of the full radius and into the size the wedge is
    drawn at.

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
    ``max_radius`` is the full radius in points: a pie is drawn like a marker,
    round at any shape of the Axes.

    Returns: the rows of the wedges, pie after pie in the order the pies first
    appear and in wedge order within a pie, with six columns added: ``start``
    (degrees, where the wedge begins), ``sweep`` (degrees, clockwise from there),
    ``end`` (degrees, where it ends: ``start`` less ``sweep``), ``size`` (the
    fraction of the full radius), ``wedge_s`` (the wedge's size as a marker's:
    its radius in points, squared) and ``full_s`` (the same for the full
    radius, which a ring is drawn at). This is what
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
        starts = start_angle - before
        pies.append(
            wedges.assign(
                start=starts,
                sweep=sweeps,
                end=starts - sweeps,
                size=sizes,
                wedge_s=np.square(max_radius * sizes),
                full_s=float(np.square(max_radius)),
            )
        )
    if not pies:
        nothing = pd.Series(dtype="float64")
        added = ("start", "sweep", "end", "size", "wedge_s", "full_s")
        return rows.assign(**dict.fromkeys(added, nothing))
    return pd.concat(pies, ignore_index=True)
