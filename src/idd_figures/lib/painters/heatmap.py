"""Heatmap painter: a table of values as coloured cells, optionally with the value written in.

One row per cell, with the cell's four edges and its value. Each cell is a
rectangle drawn at the edges it is handed, so the Axes keeps whatever shape its
layout cell has (no aspect ratio is set).

Math before it can draw: each cell's place (column ``k`` centred on x = ``k``;
row ``k`` of ``n`` on y = ``n - 1 - k``, the first row on top; its edges half a
unit to either side of the centre), and, for values written in the cells, each
text's tone against its cell. Helpers:
:func:`idd_figures.lib.helpers.heatmap.heatmap_cells` and
:func:`idd_figures.lib.helpers.heatmap.text_tones`, both recommended in the
caller. Data contract: one row per cell with its left, right, bottom and top
edge and a value (missing for an empty cell), and, for a text, its centre; at
most one row per cell. Axes precondition: none. The painter sets nothing on the
Axes: the names at the positions are the cell's ``xticks`` / ``yticks``
(:func:`idd_figures.lib.helpers.ticks.category_ticks`, with ``reverse=True`` for
the rows).
"""

from __future__ import annotations

import numpy as np
from matplotlib.collections import PolyCollection

__all__ = ["heatmap_panel"]


def heatmap_panel(
    ax,
    df,
    *,
    value,
    edges=("left", "right", "bottom", "top"),
    x="column",
    y="row",
    cmap="viridis",
    norm=None,
    fmt=None,
    text_color=None,
    text_style=None,
    edgecolor="none",
    linewidth=0.0,
):
    """Draw one coloured cell per row of ``df`` onto ``ax`` and return ``ax``.

    Each row is a cell: ``edges`` names the four columns holding its left,
    right, bottom and top edge, and ``value`` what it is coloured by. The cell is
    the rectangle between those edges; a row whose value is missing is left
    empty, as is any place no row covers. The view ends on the outermost edges.
    :func:`idd_figures.lib.helpers.heatmap.heatmap_cells` gives the cells of a
    table their edges, and their centres in ``column`` and ``row``.

    The colours come from ``cmap`` and ``norm`` (None: the values' own range);
    pass the same ``norm`` to ``ScalarMappable(norm, cmap)`` for the colour bar.
    ``fmt`` (a ``str.format`` pattern, ``"{:.2f}"``) writes each value at its
    cell's centre, which ``x`` and ``y`` name. ``text_color`` names a column holding each text's colour
    (:func:`idd_figures.lib.helpers.heatmap.text_tones` makes the one that is
    dark on a light cell and light on a dark one); without it the texts take
    ``text_style``'s colour, or matplotlib's. ``text_style`` is the texts'
    keyword arguments over font size 8. ``edgecolor`` / ``linewidth`` draw the
    cells' borders. The painter names no tick: the categories' names, their
    rotation and font are the cell's (``xticks=category_ticks(columns)``,
    ``yticks=category_ticks(rows, reverse=True)``), as are the axis labels and
    the limits.
    """
    if len(df) == 0:
        return ax
    absent = [name for name in edges if name not in df.columns]
    if absent:
        msg = (
            f"heatmap_panel: no column {absent} for the cells' edges; "
            "helpers.heatmap.heatmap_cells gives a table's cells theirs"
        )
        raise ValueError(msg)
    if df.duplicated(list(edges)).any():
        msg = "more than one row for a cell; heatmap_panel draws one cell per row"
        raise ValueError(msg)
    left, right, bottom, top = (df[name].to_numpy(dtype="float64") for name in edges)
    values = df[value].to_numpy(dtype="float64")
    corners = [
        [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for x0, x1, y0, y1 in zip(left, right, bottom, top, strict=True)
    ]
    cells = PolyCollection(
        corners,
        cmap=cmap,
        norm=norm,
        edgecolors=edgecolor,
        linewidths=linewidth,
        antialiaseds=False,  # as pcolormesh: no seam between two cells
    )
    cells.set_array(np.ma.masked_invalid(values))
    cells.autoscale_None()  # a norm without limits takes the values' range now, for a colour bar
    # every edge is sticky, so the view ends on the outermost ones, with no margin
    cells.sticky_edges.x.extend([*left, *right])  # type: ignore[union-attr]  # a list at run time
    cells.sticky_edges.y.extend([*bottom, *top])  # type: ignore[union-attr]
    ax.add_collection(cells)
    ax.autoscale_view()
    if fmt is not None:
        style = {"fontsize": 8, "ha": "center", "va": "center", **(text_style or {})}
        absent_tones = [None for _ in range(len(df))]
        tones = absent_tones if text_color is None else df[text_color].tolist()
        for column, row, cell, tone in zip(df[x], df[y], values, tones, strict=True):
            if np.isfinite(cell):
                look = style if tone is None else {**style, "color": tone}
                ax.text(column, row, fmt.format(cell), **look)
    return ax
