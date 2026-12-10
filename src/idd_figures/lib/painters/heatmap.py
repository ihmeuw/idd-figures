"""Heatmap painter: a table of values as coloured cells, optionally with the value written in.

One row per cell, with the cell's position on each axis and its value. The cells
are a ``pcolormesh`` of unit cells centred on those positions, so the Axes keeps
whatever shape its layout cell has (no aspect ratio is set).

Math before it can draw: each cell's place (column ``k`` at x = ``k``; row ``k``
of ``n`` at y = ``n - 1 - k``, the first row on top), and, for values written in
the cells, each text's tone against its cell. Helpers:
:func:`idd_figures.lib.helpers.heatmap.heatmap_cells` and
:func:`idd_figures.lib.helpers.heatmap.text_tones`, both recommended in the
caller. Data contract: one row per cell with whole-number positions and a value
(missing for an empty cell); at most one row at a position. Axes precondition:
none. The painter sets nothing on the Axes: the names at the positions are the
cell's ``xticks`` / ``yticks``
(:func:`idd_figures.lib.helpers.ticks.category_ticks`, with ``reverse=True`` for
the rows).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = ["heatmap_panel"]


def _positions(df, column):
    """The whole-number positions in ``column``."""
    at = pd.to_numeric(df[column], errors="coerce").to_numpy(dtype="float64")
    if not (np.isfinite(at).all() and (at == np.round(at)).all()):
        msg = (
            f"{column!r} does not hold whole-number positions; heatmap_panel draws each row's "
            "cell at its position (helpers.heatmap.heatmap_cells gives a table's cells theirs)"
        )
        raise ValueError(msg)
    return at.astype(int)


def _mesh(columns, rows, values):
    """What ``pcolormesh`` takes for unit cells centred on the positions: the cells' edges
    on each axis and the matrix of values, bottom row first."""
    if len(np.unique(np.column_stack([rows, columns]), axis=0)) != len(values):
        msg = "more than one row at a position; heatmap_panel draws one cell per position"
        raise ValueError(msg)
    left, right, bottom, top = columns.min(), columns.max(), rows.min(), rows.max()
    matrix = np.full((top - bottom + 1, right - left + 1), np.nan)
    matrix[rows - bottom, columns - left] = values
    return np.arange(left, right + 2) - 0.5, np.arange(bottom, top + 2) - 0.5, matrix


def heatmap_panel(
    ax,
    df,
    *,
    value,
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

    Each row is a cell: ``x`` and ``y`` hold its whole-number position on each
    axis and ``value`` what it is coloured by. The cell is one unit wide and
    high, centred on its position; a row whose value is missing, and a position
    with no row, is left empty.
    :func:`idd_figures.lib.helpers.heatmap.heatmap_cells` gives the cells of a
    table these positions.

    The colours come from ``cmap`` and ``norm`` (None: the values' own range);
    pass the same ``norm`` to ``ScalarMappable(norm, cmap)`` for the colour bar.
    ``fmt`` (a ``str.format`` pattern, ``"{:.2f}"``) writes each value in its
    cell. ``text_color`` names a column holding each text's colour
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
    columns, rows = _positions(df, x), _positions(df, y)
    values = df[value].to_numpy(dtype="float64")
    x_edges, y_edges, matrix = _mesh(columns, rows, values)
    ax.pcolormesh(
        x_edges,
        y_edges,
        np.ma.masked_invalid(matrix),
        cmap=cmap,
        norm=norm,
        edgecolors=edgecolor,
        linewidth=linewidth,
    )
    if fmt is not None:
        style = {"fontsize": 8, "ha": "center", "va": "center", **(text_style or {})}
        tones = [None] * len(df) if text_color is None else df[text_color].tolist()
        for column, row, cell, tone in zip(columns, rows, values, tones, strict=True):
            if np.isfinite(cell):
                look = style if tone is None else {**style, "color": tone}
                ax.text(column, row, fmt.format(cell), **look)
    return ax
