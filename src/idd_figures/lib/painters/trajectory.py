"""Connected-trajectory painter: path(s) through (x, y) with start/end markers.

A connected scatter ordered by a sequence column (e.g. year), optionally one
path per group, with distinct markers at the first and last point of each path.
"""

from __future__ import annotations

import matplotlib.pyplot as plt

from idd_figures.lib.frames import flagged, level_order

__all__ = ["plot_trajectory", "trajectory_panel"]


def trajectory_panel(
    ax,
    df,
    *,
    x,
    y,
    order,
    group=None,
    group_order=None,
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
    labels=None,
):
    """Draw connected trajectory(ies) onto ``ax`` and return ``ax``.

    Points within a path are ordered by ``order``. With ``group`` set, one path
    is drawn per group (colour from ``colors[group]`` else ``color``), the groups
    in ``group_order`` (their first appearance in the rows when None; a group not
    listed is not drawn). That is also the order of the legend entries.
    ``end_markers`` are the (first, last) markers placed at the path ends;
    ``None`` draws none.

    ``alpha`` is the opacity of the line and of the markers along it.
    ``marker_s=None`` draws no marker along the path, and ``marker_where`` names
    a boolean column that selects the rows that get one. ``end_values`` are the
    two ``order`` values that get the end markers (each path's own first and
    last when None); ``end_hollow`` gives the first or the last end marker a
    white face with an edge in the path's colour.

    ``labels`` maps a group to the legend label of its line; a group without one
    gets no legend entry.

    An interval at chosen points and a text beside them are separate calls on
    the same Axes (:func:`annotations.interval_bars`,
    :func:`annotations.point_labels`; both take ``hue`` with a colour per group,
    so they can follow the paths' colours).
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

    if group is None:
        _draw(df, color, None)
    else:
        for key in level_order(df[group], group_order):
            _draw(df[df[group] == key], colors.get(key, color), labels.get(key))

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
