"""Ternary composition painters (mpltern engine).

``composition_panel`` draws a scatter of three shares on a ternary axis, coloured
by a fourth column; ``composition_arrows_panel`` draws an arrow per row between
two such points (a unit's shares at two times).
mpltern is an OPTIONAL dependency, imported lazily; the painter draws on a
ternary Axes the layout creates (``projection="ternary"``), like a map's
GeoAxes. The grid is the caller's (``tax.grid``; ``plot_composition`` takes
``gridlines``). The standalone figure-owning layout lives in
:mod:`idd_figures.lib.layouts.composition` (painters never own a Figure).

A row with a negative share lies outside the triangle. The ternary Axes draws
it like any other row once its limits reach that far (``tax.set_ternary_lim``,
or ``plot_composition(ternary_lim=...)``); at the default limits it is clipped.
The painter leaves the limits to the caller, and dropping or clamping such rows
is data preparation, also the caller's.

Data contract: one row per point (``composition_panel``) or per arrow
(``composition_arrows_panel``), with three share columns per point. Axes
precondition: a ``projection="ternary"`` Axes. The painters set nothing on it:
the names of the three corners, the grid and the limits are the cell's
(:func:`idd_figures.lib.layouts.composition.corner_labels` gives the cell's
``axes=`` items for the names; ``plot_composition`` sets them itself).

Math before they can draw: none for ``composition_panel``. For
``composition_arrows_panel``, each end of an arrow scaled to the sum the Axes
puts its points on: :func:`idd_figures.lib.helpers.composition.scale_shares`,
recommended in the caller. A text beside the points is
:func:`annotations.point_labels` on the points' place on the Axes' plane, which
:func:`idd_figures.lib.helpers.composition.ternary_xy` gives (it takes the
Axes: recommended in the layout's cell, with ``on_axes``).
"""

from __future__ import annotations

import numpy as np

__all__ = ["composition_arrows_panel", "composition_panel"]


def composition_panel(
    tax,
    df,
    *,
    components,
    color_col,
    cmap="viridis",
    s=6,
    alpha=0.4,
    norm=None,
    edgecolors=None,
    linewidths=None,
    marker=None,
    unit_triangle=None,
):
    """Scatter three shares on a ternary Axes ``tax``; return ``tax``.

    ``components`` is the (top, left, right) triple of column names. The three
    are drawn as given: the ternary Axes places a row by its shares of the
    row's sum, so they need not sum to 1. ``tax`` must be a
    ``projection="ternary"`` Axes (the layout creates it). The painter sets no
    grid, no limits and no corner label.

    ``norm`` fixes the colour scale: pass the same one to every call that shares
    a colour bar (a second call that draws some rows with another ``marker`` or
    with ``edgecolors`` / ``linewidths``, another panel), and build the bar from
    ``ScalarMappable(norm, cmap)``. A text beside the points is a separate
    painter call, as on a plain Axes: ``paint(point_labels,
    on_axes(ternary_xy, rows, components=components), x="x", y="y",
    text="name")`` (:func:`idd_figures.lib.helpers.composition.ternary_xy`).

    ``unit_triangle`` outlines the triangle of shares between 0 and 1: ``True``,
    or a dict of ``Axes.plot`` line options over the default thin black line.
    It is the reference to draw when the limits are widened to show rows with a
    negative share (at the default limits it coincides with the axes' frame).
    """
    a, b, c = components
    data = df[[a, b, c]].to_numpy(dtype="float64")
    tax.scatter(
        data[:, 0],
        data[:, 1],
        data[:, 2],
        c=df[color_col],
        cmap=cmap,
        s=s,
        alpha=alpha,
        norm=norm,
        edgecolors=edgecolors,
        linewidths=linewidths,
        marker=marker,
    )
    if unit_triangle:
        style = {"color": "black", "linewidth": 0.8}
        if unit_triangle is not True:
            style.update(unit_triangle)
        tax.plot([1, 0, 0, 1], [0, 1, 0, 0], [0, 0, 1, 0], **style)
    return tax


def composition_arrows_panel(
    tax,
    df,
    *,
    start,
    end,
    color_col=None,
    cmap="viridis",
    norm=None,
    color="C0",
    width=0.004,
    alpha=0.8,
    zorder=None,
):
    """Draw one arrow per row between two share points on a ternary Axes; return ``tax``.

    ``start`` and ``end`` are the (top, left, right) column triples of the
    arrow's tail and head. Both are on the scale the ternary Axes puts its
    points on: each triple sums to the Axes' ``ternary_sum`` (1 unless the Axes
    was made with another), which
    :func:`idd_figures.lib.helpers.composition.scale_shares` sees to; triples on
    another scale raise, because the arrows would be drawn in the wrong place.
    ``tax`` must be a ``projection="ternary"`` Axes.

    With ``color_col`` the arrows are coloured by that column through ``cmap``
    and ``norm`` (build the colour bar from ``ScalarMappable(norm, cmap)`` on the
    same ``norm``); without it every arrow takes ``color``. ``width`` is the
    shaft's width as a fraction of the Axes' width (matplotlib's ``quiver``).
    The painter names no corner, so the arrows can be a painter call after
    :func:`composition_panel` in the same cell.
    """
    tails = df[list(start)].to_numpy(dtype="float64")
    heads = df[list(end)].to_numpy(dtype="float64")
    # The Axes scales every point to its ternary_sum; the step between two points is
    # only tail-to-head when both ends are on that scale.
    for name, ends in (("start", tails), ("end", heads)):
        if not np.allclose(ends.sum(axis=1), tax.ternary_sum):
            msg = (
                f"composition_arrows_panel: the {name} shares do not sum to the Axes' "
                f"ternary_sum ({tax.ternary_sum}); scale them first with "
                "helpers.composition.scale_shares(df, start, end)"
            )
            raise ValueError(msg)
    steps = heads - tails  # quiver takes a tail and a step
    # angles/scale_units/scale: the arrow runs exactly from its tail to its head
    options = {"angles": "xy", "scale_units": "xy", "scale": 1, "width": width, "alpha": alpha}
    if zorder is not None:
        options["zorder"] = zorder
    if color_col is None:
        tax.quiver(*tails.T, *steps.T, color=color, **options)
    else:
        tones = df[color_col].to_numpy(dtype="float64")
        tax.quiver(*tails.T, *steps.T, tones, cmap=cmap, norm=norm, **options)
    return tax
