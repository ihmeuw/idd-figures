"""Pie painter: one pie per position, sized in points.

A pie is placed like a scatter marker: its centre is a point in data
coordinates and its radius is in points, so the pies are round at any axes
shape and no aspect ratio is set. Wedges that start at given angles, sweep given
angles and have given radii cover the pie kinds: shares at one radius, pies
sized by a total, wedges of equal angle whose radius is the value, wedges whose
angle and radius read different columns.

Math before it can draw: each wedge's start angle, sweep and size from the
values. Helper: :func:`idd_figures.lib.helpers.pies.pie_wedges`, recommended in
the caller. A full radius that depends on the size of the Axes (so many pies
side by side) is math on the Axes, the cell's.

Data contract: one row per wedge with the pie's position in ``x`` (and ``y``),
the wedge's part in ``hue``, and its ``start`` (degrees), ``sweep`` (degrees,
clockwise) and ``size`` (fraction of the full radius). Axes precondition: the
limits hold the pies. Like markers, the pies' extent in points is not part of
the data limits, so the caller's limits (or margins) go around the centres. For
a row of pies the positions are the pies' codes
(:func:`idd_figures.lib.colors.category_codes`) and the names under them are the
cell's ``xticks`` (:func:`idd_figures.lib.helpers.ticks.category_ticks`).
"""

from __future__ import annotations

import numpy as np
from matplotlib.collections import PathCollection
from matplotlib.path import Path
from matplotlib.transforms import IdentityTransform

from idd_figures.lib.frames import level_order

__all__ = ["pies_panel"]

_FULL_TURN = 360.0
_RING = {"facecolor": "none", "edgecolor": "0.4", "linestyle": ":", "linewidth": 0.8}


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
    start="start",
    sweep="sweep",
    size="size",
    colors=None,
    max_radius=20.0,
    ring=None,
    edgecolor="white",
    linewidth=0.5,
    alpha=None,
    zorder=None,
):
    """Draw the wedges of ``df`` onto ``ax``, one pie per position, and return ``ax``.

    ``df`` has one row per wedge, as
    :func:`idd_figures.lib.helpers.pies.pie_wedges` returns them. A wedge is
    centred at its ``x`` (and ``y``; 0 when None) in data coordinates, begins at
    its ``start`` angle (degrees; 90 is the top), runs clockwise over its
    ``sweep`` and reaches its ``size`` times ``max_radius`` (the full radius, in
    points). A wedge with no sweep or no size is not drawn. The wedges are
    coloured by ``colors[hue value]`` (the colour cycle, in the order the values
    first appear in the rows, when None).

    ``ring`` draws the circle of the full radius behind every pie: ``True`` for
    a dotted outline, or a dict of patch options over it (``facecolor`` to fill
    it). The wedges are one collection with no legend entries; build the legend
    from the same colours with :func:`idd_figures.lib.style.legend_handles`.
    """
    palette = colors
    if palette is None:
        palette = {key: f"C{k}" for k, key in enumerate(level_order(df[hue]))}
    heights = np.zeros(len(df)) if y is None else df[y].to_numpy()
    positions = list(zip(df[x].to_numpy(), heights, strict=True))
    paths, radii, centres, faces = [], [], [], []
    for centre, key, begin, turn, part in zip(
        positions,
        df[hue],
        df[start].to_numpy(dtype="float64"),
        df[sweep].to_numpy(dtype="float64"),
        df[size].to_numpy(dtype="float64"),
        strict=True,
    ):
        if turn > 0 and part > 0:
            paths.append(_wedge(begin, turn))
            radii.append(max_radius * part)
            centres.append(centre)
            faces.append(palette[key])
    rings = list(dict.fromkeys(positions))  # every pie's centre once, in order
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
