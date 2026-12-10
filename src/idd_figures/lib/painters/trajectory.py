"""Connected-trajectory painter: path(s) through (x, y) with start/end markers.

A connected scatter through the rows in their order (e.g. year by year),
optionally one path per group, with distinct markers at the first and last point
of each path.

Math before it can draw: the order of a path's points, when the rows are not
already in it: :func:`idd_figures.lib.helpers.order.sort_within` (recommended in
the caller). Data contract: one row per point of a path, the points of a path in
the order they are joined, with the position in ``x`` and ``y``; optionally a
column that says which path a row belongs to. Axes precondition: none. The
painter sets nothing on the Axes: the axis labels are the cell's.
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
    group=None,
    group_order=None,
    colors=None,
    color="C0",
    lw=1.5,
    marker_s=45,
    end_s=140,
    end_markers=("v", "^"),
    edgecolors="k",
    zorder=2,
    marker_zorder=3,
    end_zorder=4,
    alpha=None,
    marker_where=None,
    end_col=None,
    end_values=None,
    end_hollow=(False, False),
    labels=None,
):
    """Draw connected trajectory(ies) onto ``ax`` and return ``ax``.

    The points of a path are joined in the rows' order: the painter does not
    sort (``sort_within(df, "year", within=group)``,
    :func:`idd_figures.lib.helpers.order.sort_within`, is the caller's). With
    ``group`` set, one path is drawn per group (colour from ``colors[group]``
    else ``color``), the groups in ``group_order`` (their first appearance in
    the rows when None; a group not listed is not drawn). That is also the order
    of the legend entries. ``end_markers`` are the (first, last) markers placed
    at the path ends; ``None`` draws none.

    The line sits at ``zorder``, the markers along it at ``marker_zorder`` and
    the end markers at ``end_zorder`` (2, 3 and 4: each over the one before); a
    path raised with ``zorder`` needs the other two raised with it.

    ``alpha`` is the opacity of the line and of the markers along it.
    ``marker_s=None`` draws no marker along the path, and ``marker_where`` names
    a boolean column that selects the rows that get one. The end markers go on
    each path's first and last row; with ``end_col`` and ``end_values`` they go
    on the rows whose ``end_col`` value is the first and the second of
    ``end_values`` (two years, say) instead. ``end_hollow`` gives the first or
    the last end marker a white face with an edge in the path's colour.

    ``labels`` maps a group to the legend label of its line; a group without one
    gets no legend entry.

    An interval at chosen points and a text beside them are separate calls on
    the same Axes (:func:`annotations.interval_bars`,
    :func:`annotations.point_labels`; both take ``hue`` with a colour per group,
    so they can follow the paths' colours).
    """
    colors = colors or {}
    labels = labels or {}
    if (end_col is None) != (end_values is None):
        msg = "trajectory_panel: end_col and end_values are given together (or neither)"
        raise ValueError(msg)

    def _draw(g, c, name):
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
                zorder=marker_zorder,
            )
        if end_markers and len(g):
            if end_col is None:
                ends = (g.iloc[[0]], g.iloc[[-1]])
            else:
                ends = tuple(g[g[end_col] == value] for value in end_values)
            for pt, mk, hollow in zip(ends, end_markers, end_hollow, strict=True):
                face = (
                    {"facecolors": "white", "edgecolors": c}
                    if hollow
                    else {"color": c, "edgecolors": edgecolors}
                )
                ax.scatter(pt[x], pt[y], s=end_s, marker=mk, zorder=end_zorder, **face)

    if group is None:
        _draw(df, color, None)
    else:
        for key in level_order(df[group], group_order):
            _draw(df[df[group] == key], colors.get(key, color), labels.get(key))
    return ax


def plot_trajectory(
    df, *, order=None, ax=None, figsize=(8, 6), title=None, xlabel=None, ylabel=None, **opts
):
    """A trajectory figure of one panel; returns the Axes.

    As the figure function (a caller) it puts each path's rows in the order of
    the ``order`` column (:func:`idd_figures.lib.helpers.order.sort_within`;
    None joins the rows as they run), makes the Axes (unless ``ax`` is given),
    calls ``trajectory_panel`` with ``opts`` and sets the ``title`` and the axis
    labels. ``end_values`` without an ``end_col`` are values of ``order``.
    """
    from idd_figures.lib.helpers.order import sort_within

    if order is not None:
        df = sort_within(df, order, within=opts.get("group"))
        if opts.get("end_values") is not None:
            opts.setdefault("end_col", order)
    if ax is None:
        _, ax = plt.subplots(figsize=figsize)
    trajectory_panel(ax, df, **opts)
    if xlabel is not None:
        ax.set_xlabel(xlabel)
    if ylabel is not None:
        ax.set_ylabel(ylabel)
    if title is not None:
        ax.set_title(title)
    return ax
