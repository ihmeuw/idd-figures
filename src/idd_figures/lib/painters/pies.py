"""Pie painter: one pie per position, sized in points.

A pie is placed like a scatter marker: its centre is a point in data
coordinates and its radius is in points, so the pies are round at any axes
shape and no aspect ratio is set. Wedges with given angles and given sizes
cover the pie kinds: shares at one radius, pies sized by a total, wedges of
equal angle whose radius is the value, wedges whose angle and radius read
different columns.

Math before it can draw: each wedge's two angles from the values, and its size
(its radius in points, squared, as a marker's size is given). Helper:
:func:`idd_figures.lib.helpers.pies.pie_wedges`, recommended in the caller. A
full radius that depends on the size of the Axes (so many pies side by side) is
math on the Axes, the cell's.

Data contract: one row per wedge with the pie's position in ``x`` (and ``y``),
the wedge's part in ``hue``, its ``start`` and ``end`` angles (degrees; the
wedge runs clockwise from the first to the second), its ``sweep`` (degrees) and
its size ``wedge_s``; for a ring, the size of the full radius in ``full_s``.
Axes precondition: the limits hold the pies. Like markers, the pies' extent in
points is not part of the data limits, so the caller's limits (or margins) go
around the centres. For a row of pies the positions are the pies' codes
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


def _wedge(start, end, sweep):
    """The unit-circle path of a wedge running clockwise from ``start`` to ``end`` (degrees)."""
    if sweep >= _FULL_TURN:
        return Path.unit_circle()  # a full wedge would draw a seam along its closing radius
    return Path.wedge(end, start)  # matplotlib runs a wedge counterclockwise


def _point_sized(paths, sizes, centres, **style):
    """Unit-circle ``paths`` at ``centres`` in data coordinates, each at its marker size."""
    # As for a scatter marker: the collection scales each path by sqrt(size) points.
    collection = PathCollection(paths, sizes=sizes, offsets=centres, **style)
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
    end="end",
    sweep="sweep",
    s="wedge_s",
    ring_s="full_s",
    colors=None,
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
    its ``start`` angle (degrees; 90 is the top), runs clockwise to its ``end``
    angle (over its ``sweep``; a sweep of a full turn is drawn as a circle) and
    is as large as its ``s`` column says: a marker size, the radius in points
    squared. A wedge with no sweep or no size is not drawn. The wedges are
    coloured by ``colors[hue value]`` (the colour cycle, in the order the values
    first appear in the rows, when None).

    ``ring`` draws the circle of the full radius behind every pie, at the size in
    the ``ring_s`` column: ``True`` for a dotted outline, or a dict of patch
    options over it (``facecolor`` to fill it). The ring is drawn before the
    wedges and takes their ``zorder``, unless the dict gives it one of its own.
    The wedges are one collection with no
    legend entries; build the legend
    from the same colours with
    :func:`idd_figures.lib.helpers.legend.legend_entries`.
    """
    palette = colors
    if palette is None:
        palette = {key: f"C{k}" for k, key in enumerate(level_order(df[hue]))}
    heights = np.zeros(len(df)) if y is None else df[y].to_numpy()
    positions = list(zip(df[x].to_numpy(), heights, strict=True))
    paths, sizes, centres, faces = [], [], [], []
    for centre, key, begin, finish, turn, large in zip(
        positions,
        df[hue],
        df[start].to_numpy(dtype="float64"),
        df[end].to_numpy(dtype="float64"),
        df[sweep].to_numpy(dtype="float64"),
        df[s].to_numpy(dtype="float64"),
        strict=True,
    ):
        if turn > 0 and large > 0:
            paths.append(_wedge(begin, finish, turn))
            sizes.append(large)
            centres.append(centre)
            faces.append(palette[key])
    level = {} if zorder is None else {"zorder": zorder}
    place = {"offset_transform": ax.transData}
    if ring and positions:
        full = dict(zip(positions, df[ring_s].to_numpy(dtype="float64"), strict=True))
        rings = list(full)  # every pie's centre once, in order
        style = {**_RING, **(ring if ring is not True else {})}
        circles = [Path.unit_circle() for _ in rings]
        # drawn before the wedges, so at the same z-order it is behind them
        ax.add_collection(
            _point_sized(circles, [full[at] for at in rings], rings, **place, **{**level, **style})
        )
    if paths:
        ax.add_collection(
            _point_sized(
                paths,
                sizes,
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
