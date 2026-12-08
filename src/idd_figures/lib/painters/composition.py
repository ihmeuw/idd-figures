"""Ternary composition painters (mpltern engine).

``composition_panel`` draws a scatter of three shares on a ternary axis, coloured
by a fourth column; ``composition_arrows_panel`` draws an arrow per row between
two such points (a unit's shares at two times).
mpltern is an OPTIONAL dependency, imported lazily; the painter draws on a
ternary Axes the layout creates (``projection="ternary"``), like a map's
GeoAxes. ``gridlines`` is exposed so callers can turn mpltern's grid off and
hand-draw their own later. The standalone figure-owning layout lives in
:mod:`idd_figures.lib.layouts.composition` (painters never own a Figure).

A row with a negative share lies outside the triangle. The ternary Axes draws
it like any other row once its limits reach that far (``tax.set_ternary_lim``,
or ``plot_composition(ternary_lim=...)``); at the default limits it is clipped.
The painter leaves the limits to the caller, and dropping or clamping such rows
is data preparation, also the caller's.
"""

from __future__ import annotations

import pandas as pd

from idd_figures.lib.painters.annotations import point_labels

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
    labels=None,
    gridlines=True,
    normalize=True,
    norm=None,
    edgecolors=None,
    linewidths=None,
    marker=None,
    text=None,
    text_where=None,
    text_style=None,
    unit_triangle=None,
):
    """Scatter three shares on a ternary Axes ``tax``; return ``tax``.

    ``components`` is the (top, left, right) triple of column names. With
    ``normalize`` the three are rescaled to sum to 1 per row. ``tax`` must be a
    ``projection="ternary"`` Axes (the layout creates it).

    ``norm`` fixes the colour scale: pass the same one to every call that shares
    a colour bar (a second call that draws some rows with another ``marker`` or
    with ``edgecolors`` / ``linewidths``, another panel), and build the bar from
    ``ScalarMappable(norm, cmap)``. ``text`` names a column written beside the
    points, for the rows where the boolean column ``text_where`` is true when
    that is given (``text_style``: the keyword arguments of
    :func:`annotations.point_labels`). It is an argument here, where on a plain
    Axes it is a separate call, because a label's place is this painter's
    projection of the three shares, which a caller does not have.

    ``unit_triangle`` outlines the triangle of shares between 0 and 1: ``True``,
    or a dict of ``Axes.plot`` line options over the default thin black line.
    It is the reference to draw when the limits are widened to show rows with a
    negative share (at the default limits it coincides with the axes' frame).
    """
    a, b, c = components
    data = df[[a, b, c]].to_numpy(dtype="float64")
    if normalize:
        data = data / data.sum(axis=1, keepdims=True)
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
    if text is not None:
        # Axes.annotate reads a point as (x, y): project the shares to the plane first.
        xy = tax.transProjection.transform(data)
        placed = pd.DataFrame({"x": xy[:, 0], "y": xy[:, 1], "text": df[text].to_numpy()})
        if text_where is not None:
            placed["where"] = df[text_where].to_numpy()
        point_labels(
            tax,
            placed,
            x="x",
            y="y",
            text="text",
            where=None if text_where is None else "where",
            **(text_style or {}),
        )
    if unit_triangle:
        style = {"color": "black", "linewidth": 0.8}
        if unit_triangle is not True:
            style.update(unit_triangle)
        tax.plot([1, 0, 0, 1], [0, 1, 0, 0], [0, 0, 1, 0], **style)
    labels = labels or [comp.replace("_index", "").replace("_", " ") for comp in components]
    tax.set_tlabel(labels[0])
    tax.set_llabel(labels[1])
    tax.set_rlabel(labels[2])
    # grid(visible=False, linewidth=...) turns the grid ON (matplotlib enables it whenever
    # line properties are passed), so the style goes only with visible=True.
    if gridlines:
        tax.grid(visible=True, linewidth=0.4)
    else:
        tax.grid(visible=False)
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
    labels=None,
    zorder=None,
):
    """Draw one arrow per row between two share points on a ternary Axes; return ``tax``.

    ``start`` and ``end`` are the (top, left, right) column triples of the
    arrow's tail and head. Each triple is placed where the ternary Axes places
    any point: scaled so that it sums to the Axes' ``ternary_sum``. ``tax`` must
    be a ``projection="ternary"`` Axes.

    With ``color_col`` the arrows are coloured by that column through ``cmap``
    and ``norm`` (build the colour bar from ``ScalarMappable(norm, cmap)`` on the
    same ``norm``); without it every arrow takes ``color``. ``width`` is the
    shaft's width as a fraction of the Axes' width (matplotlib's ``quiver``).
    ``labels`` names the three corners; None leaves the corner labels alone, so
    the arrows can be a layer over :func:`composition_panel`.
    """
    tails = df[list(start)].to_numpy(dtype="float64")
    heads = df[list(end)].to_numpy(dtype="float64")
    # The Axes scales every point to its ternary_sum; the step between two points is
    # only tail-to-head when both ends are on that scale.
    total = tax.ternary_sum
    tails = tails / tails.sum(axis=1, keepdims=True) * total
    heads = heads / heads.sum(axis=1, keepdims=True) * total
    steps = heads - tails
    # angles/scale_units/scale: the arrow runs exactly from its tail to its head
    options = {"angles": "xy", "scale_units": "xy", "scale": 1, "width": width, "alpha": alpha}
    if zorder is not None:
        options["zorder"] = zorder
    if color_col is None:
        tax.quiver(*tails.T, *steps.T, color=color, **options)
    else:
        tones = df[color_col].to_numpy(dtype="float64")
        tax.quiver(*tails.T, *steps.T, tones, cmap=cmap, norm=norm, **options)
    if labels is not None:
        tax.set_tlabel(labels[0])
        tax.set_llabel(labels[1])
        tax.set_rlabel(labels[2])
    return tax
