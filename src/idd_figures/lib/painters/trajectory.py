"""Connected-trajectory painter: path(s) through (x, y) with start/end markers.

A connected scatter ordered by a sequence column (e.g. year), optionally one
path per group, with distinct markers at the first and last point of each path.
"""

from __future__ import annotations

import matplotlib.pyplot as plt

from idd_figures.lib.frames import flagged
from idd_figures.lib.painters.annotations import interval_bars, point_labels

__all__ = ["plot_trajectory", "trajectory_panel"]


def trajectory_panel(
    ax,
    df,
    *,
    x,
    y,
    order,
    group=None,
    colors=None,
    color="C0",
    lw=1.5,
    marker_s=45,
    end_s=140,
    end_markers=("v", "^"),
    edgecolors="k",
    xlabel=None,
    ylabel=None,
    zorder=2,
    alpha=None,
    marker_where=None,
    end_values=None,
    end_hollow=(False, False),
    xerr=None,
    yerr=None,
    err_where=None,
    err_style=None,
    text=None,
    text_where=None,
    text_style=None,
    labels=None,
):
    """Draw connected trajectory(ies) onto ``ax`` and return ``ax``.

    Points within a path are ordered by ``order``. With ``group`` set, one path
    is drawn per group (colour from ``colors[group]`` else ``color``).
    ``end_markers`` are the (first, last) markers placed at the path ends;
    ``None`` draws none.

    ``alpha`` is the opacity of the line and of the markers along it.
    ``marker_s=None`` draws no marker along the path, and ``marker_where`` names
    a boolean column that selects the rows that get one. ``end_values`` are the
    two ``order`` values that get the end markers (each path's own first and
    last when None); ``end_hollow`` gives the first or the last end marker a
    white face with an edge in the path's colour.

    ``xerr`` / ``yerr`` are ``(lo, hi)`` column pairs holding interval ENDS,
    drawn in the path's colour for every row, or for the rows where the boolean
    column ``err_where`` is true (``err_style``: the keyword arguments of
    :func:`annotations.interval_bars`). ``text`` names a column written beside
    the points in the path's colour, for the rows where the boolean column
    ``text_where`` is true when that is given (``text_style``: the keyword
    arguments of :func:`annotations.point_labels`). ``labels`` maps a group to
    the legend label of its line; a group without one gets no legend entry.
    """
    colors = colors or {}
    labels = labels or {}

    def _draw(g, c, name):
        g = g.sort_values(order)
        ax.plot(g[x], g[y], "-", color=c, lw=lw, alpha=alpha, zorder=zorder, label=name)
        if marker_s is not None:
            marked = g if marker_where is None else flagged(g, marker_where)
            ax.scatter(
                marked[x],
                marked[y],
                s=marker_s,
                color=c,
                edgecolors=edgecolors,
                alpha=alpha,
                zorder=zorder + 1,
            )
        if xerr is not None or yerr is not None:
            style = {"color": c, "linewidth": 0.6, "alpha": 0.6, "zorder": zorder + 1}
            style.update(err_style or {})
            interval_bars(ax, g, x=x, y=y, xerr=xerr, yerr=yerr, where=err_where, **style)
        if end_markers and len(g):
            ends = end_values if end_values is not None else (g[order].min(), g[order].max())
            for val, mk, hollow in zip(ends, end_markers, end_hollow, strict=True):
                pt = g[g[order] == val]
                face = (
                    {"facecolors": "white", "edgecolors": c}
                    if hollow
                    else {"color": c, "edgecolors": edgecolors}
                )
                ax.scatter(pt[x], pt[y], s=end_s, marker=mk, zorder=zorder + 2, **face)
        if text is not None:
            point_labels(
                ax, g, x=x, y=y, text=text, where=text_where, **{"color": c, **(text_style or {})}
            )

    if group is None:
        _draw(df, color, None)
    else:
        for key, g in df.groupby(group):
            _draw(g, colors.get(key, color), labels.get(key))

    if xlabel is not None:
        ax.set_xlabel(xlabel)
    if ylabel is not None:
        ax.set_ylabel(ylabel)
    return ax


def plot_trajectory(df, *, ax=None, figsize=(8, 6), title=None, **opts):
    """Standalone one-painter layout for a trajectory; returns the Axes."""
    if ax is None:
        _, ax = plt.subplots(figsize=figsize)
    trajectory_panel(ax, df, **opts)
    if title is not None:
        ax.set_title(title)
    return ax
