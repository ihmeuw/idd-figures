"""Pie painter: one pie per position, sized in points.

A pie is placed like a scatter marker: its centre is a point in data
coordinates and its radius is in points, so the pies are round at any axes
shape and no aspect ratio is set. The frame is tidy: one row per wedge, with the
pie's position in ``x`` (and ``y``), the wedge's part in ``hue``, and optionally
a column for the wedge's angle and one for its radius. Those two columns give
the pie kinds: shares at one radius, pies sized by a total, wedges of equal
angle whose radius is the value, wedges whose angle and radius read different
columns.

For a row of pies the positions are the pies' codes
(:func:`idd_figures.lib.colors.category_codes`) and the names under them are the
caller's ``ax.set_xticks``. Like markers, the pies' extent in points is not part
of the data limits: set the limits (or margins) around the centres.
"""

from __future__ import annotations

import numpy as np
from matplotlib.collections import PathCollection
from matplotlib.path import Path
from matplotlib.transforms import IdentityTransform

from idd_figures.lib.frames import level_order

__all__ = ["pies_panel"]

_SCALES = ("radius", "area")
_FULL_TURN = 360.0
_RING = {"facecolor": "none", "edgecolor": "0.4", "linestyle": ":", "linewidth": 0.8}


def _sweeps(weights):
    """Each wedge's share of a full turn; equal shares when the weights sum to zero.

    A missing weight counts as zero.
    """
    weights = np.nan_to_num(weights)
    if weights.sum() <= 0:
        return np.full(len(weights), 1.0 / max(len(weights), 1))
    return weights / weights.sum()


def _wedge(start, sweep):
    """The unit-circle path of a wedge running clockwise from ``start`` over ``sweep`` degrees."""
    if sweep >= _FULL_TURN:
        return Path.unit_circle()  # a full wedge would draw a seam along its closing radius
    return Path.wedge(start - sweep, start)


def _point_sized(paths, radii, centres, **style):
    """Unit-circle ``paths`` drawn ``radii`` points large at ``centres`` in data coordinates."""
    # As for a scatter marker: the collection scales each path by sqrt(size) points.
    collection = PathCollection(paths, sizes=np.square(radii), offsets=centres, **style)
    collection.set_transform(IdentityTransform())
    return collection


def pies_panel(
    ax,
    df,
    *,
    x,
    hue,
    y=None,
    angle=None,
    radius=None,
    hue_order=None,
    colors=None,
    max_radius=20.0,
    full_value=None,
    scale="radius",
    start_angle=90.0,
    ring=None,
    edgecolor="white",
    linewidth=0.5,
    alpha=None,
    zorder=None,
):
    """Draw one pie per position in ``df`` onto ``ax`` and return ``ax``.

    ``df`` is tidy: one row per wedge. The rows that share an ``x`` (and ``y``;
    0 when None) are one pie, centred there in data coordinates. The wedges run
    clockwise from ``start_angle`` (degrees; 90 is the top) in ``hue_order``
    (their first appearance in the rows when None; a value not listed is not drawn),
    coloured by
    ``colors[hue value]`` (the colour cycle in that order when None).

    Angles: a wedge sweeps its ``angle`` value's share of the pie's sum; with
    ``angle=None`` every wedge of a pie has the same sweep. A pie whose angles
    sum to zero also gets equal sweeps.

    Radii: ``max_radius`` is the full radius in points. With ``radius=None``
    every wedge has it. Otherwise ``radius`` names a column and a wedge's radius
    is its value over ``full_value`` (the column's largest value when None)
    times the full radius; with ``scale="area"`` the square root of that ratio,
    so the wedge's area carries the value. A value per pie (its total) sizes
    whole pies; a value per wedge gives each wedge its own radius.

    ``ring`` draws the circle of the full radius behind every pie: ``True`` for
    a dotted outline, or a dict of patch options over it (``facecolor`` to fill
    it). The wedges are one collection with no legend entries; build the legend
    from the same colours with :func:`idd_figures.lib.style.legend_handles`.
    """
    if scale not in _SCALES:
        msg = f"scale must be one of {_SCALES}, got {scale!r}"
        raise ValueError(msg)
    order = level_order(df[hue], hue_order)
    palette = colors if colors is not None else {key: f"C{k}" for k, key in enumerate(order)}
    rank = {key: k for k, key in enumerate(order)}
    rows = df[df[hue].isin(order)]
    full = full_value
    if radius is not None and full is None:
        full = float(np.nanmax(rows[radius].to_numpy(dtype="float64"))) if len(rows) else 1.0
    paths, radii, centres, faces, rings = [], [], [], [], []
    for position, pie in rows.groupby([x] if y is None else [x, y], sort=False):
        centre = (position[0], 0.0 if y is None else position[1])
        wedges = pie.sort_values(hue, key=lambda keys: keys.map(rank), kind="stable")
        shares = _sweeps(
            np.ones(len(wedges)) if angle is None else wedges[angle].to_numpy(dtype="float64")
        )
        sizes = np.ones(len(wedges))
        if radius is not None:
            sizes = wedges[radius].to_numpy(dtype="float64") / full
            sizes = np.sqrt(sizes) if scale == "area" else sizes
        start = start_angle
        for key, share, size in zip(wedges[hue], shares, sizes, strict=True):
            sweep = _FULL_TURN * share
            if sweep > 0 and size > 0:
                paths.append(_wedge(start, sweep))
                radii.append(max_radius * size)
                centres.append(centre)
                faces.append(palette[key])
            start -= sweep
        rings.append(centre)
    level = {} if zorder is None else {"zorder": zorder}
    place = {"offset_transform": ax.transData}
    if ring and rings:
        style = {**_RING, **(ring if ring is not True else {})}
        circles = [Path.unit_circle()] * len(rings)
        behind = {} if zorder is None else {"zorder": zorder - 0.5}
        ax.add_collection(
            _point_sized(
                circles, np.full(len(rings), max_radius), rings, **place, **style, **behind
            )
        )
    if paths:
        ax.add_collection(
            _point_sized(
                paths,
                np.asarray(radii),
                centres,
                facecolors=faces,
                edgecolors=edgecolor,
                linewidths=linewidth,
                alpha=alpha,
                **place,
                **level,
            )
        )
    ax.autoscale_view()
    return ax
