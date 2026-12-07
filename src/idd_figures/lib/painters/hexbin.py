"""Hexbin painter: the rows of a frame counted (or reduced) in hexagonal bins of the plane.

The mark for a scatter of too many points to draw one by one. A bin is coloured
by its count, or by a statistic of a third column over the rows that fall in it.
"""

from __future__ import annotations

import numpy as np

__all__ = ["hexbin_panel"]


def hexbin_panel(
    ax,
    df,
    *,
    x,
    y,
    value=None,
    reduce=np.mean,
    gridsize=40,
    extent=None,
    mincnt=1,
    cmap="viridis",
    norm=None,
    linewidths=0.0,
    alpha=None,
    xlabel=None,
    ylabel=None,
):
    """Draw hexagonal bins of the (``x``, ``y``) plane onto ``ax`` and return ``ax``.

    A bin's colour is the number of rows in it, or, with ``value``, ``reduce``
    (a function of an array; the mean) of that column over those rows. A row
    with a missing ``x``, ``y`` or ``value`` is left out. ``gridsize`` is the
    number of hexagons across x, or an ``(nx, ny)`` pair; ``extent`` is
    ``(xmin, xmax, ymin, ymax)`` of the binned area (the data's range when
    None; panels that share bins need the same one). Bins with fewer than
    ``mincnt`` rows are left empty.

    The colours come from ``cmap`` and ``norm`` (None: linear over the bins'
    range; ``LogNorm()`` for a log scale of counts). The colour bar is
    ``ScalarMappable(norm, cmap)`` on the same ``norm`` object. A norm passed
    without limits takes the bins' range when the panel is drawn (the counts are
    not known before); it must be drawn before the bar is built.
    """
    columns = [x, y] if value is None else [x, y, value]
    rows = df.dropna(subset=columns)
    ax.hexbin(
        rows[x].to_numpy(dtype="float64"),
        rows[y].to_numpy(dtype="float64"),
        C=None if value is None else rows[value].to_numpy(dtype="float64"),
        reduce_C_function=reduce,
        gridsize=gridsize,
        extent=extent,
        mincnt=mincnt,
        cmap=cmap,
        norm=norm,
        linewidths=linewidths,
        alpha=alpha,
    )
    if xlabel is not None:
        ax.set_xlabel(xlabel)
    if ylabel is not None:
        ax.set_ylabel(ylabel)
    return ax
