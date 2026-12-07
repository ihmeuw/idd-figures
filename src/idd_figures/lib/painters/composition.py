"""Ternary composition painter (mpltern engine).

Draws a scatter of three shares on a ternary axis, coloured by a fourth column.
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

__all__ = ["composition_panel"]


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
    :func:`annotations.point_labels`).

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
