"""Heatmap painter: a table of values as coloured cells, optionally with the value written in.

The frame is tidy: one row per cell, naming its column (``x``), its row (``y``)
and its value. The cells are a ``pcolormesh`` on a unit grid, so the Axes keeps
whatever shape its layout cell has (no aspect ratio is set); the first ``y``
category is the top row, as in a table.
"""

from __future__ import annotations

import numpy as np

__all__ = ["heatmap_panel"]

_DARK_BELOW = 0.5  # a cell darker than this luminance takes white text


def _cell_matrix(df, *, x, y, value, columns, index):
    """The (rows by columns) matrix of ``value``; NaN where the frame has no row."""
    column_at = df[x].map({name: k for k, name in enumerate(columns)})
    row_at = df[y].map({name: k for k, name in enumerate(index)})
    listed = column_at.notna() & row_at.notna()
    cells = np.column_stack(
        [row_at[listed].to_numpy(dtype=int), column_at[listed].to_numpy(dtype=int)]
    )
    if len(np.unique(cells, axis=0)) != len(cells):
        msg = f"more than one row for a cell; heatmap_panel needs one row per {x!r} and {y!r}"
        raise ValueError(msg)
    matrix = np.full((len(index), len(columns)), np.nan)
    matrix[cells[:, 0], cells[:, 1]] = df.loc[listed, value].to_numpy(dtype="float64")
    return matrix


def _text_colour(rgba):
    """Black on a light cell, white on a dark one (by the cell's luminance)."""
    red, green, blue = rgba[:3]
    return "black" if 0.299 * red + 0.587 * green + 0.114 * blue > _DARK_BELOW else "white"


def heatmap_panel(
    ax,
    df,
    *,
    x,
    y,
    value,
    x_order=None,
    y_order=None,
    cmap="viridis",
    norm=None,
    fmt=None,
    text_style=None,
    edgecolor="none",
    linewidth=0.0,
    tick_rotation=0,
    tick_fontsize=None,
    xlabel=None,
    ylabel=None,
):
    """Draw ``df`` as a grid of coloured cells onto ``ax`` and return ``ax``.

    ``df`` is tidy: one row per cell with its column in ``x``, its row in ``y``
    and its ``value``. The columns run left to right in ``x_order`` and the rows
    top to bottom in ``y_order`` (the order of first appearance when None; a
    category not listed is not drawn). A cell with no row, or a missing value,
    is left empty.

    The colours come from ``cmap`` and ``norm`` (None: the values' own range);
    pass the same ``norm`` to ``ScalarMappable(norm, cmap)`` for the colour bar.
    ``fmt`` (a ``str.format`` pattern, ``"{:.2f}"``) writes each value in its
    cell, black on a light cell and white on a dark one; ``text_style`` is the
    text's keyword arguments over font size 8 (a ``color`` there replaces the
    black / white choice). ``edgecolor`` / ``linewidth`` draw the cells' borders.
    The category names are the tick labels, the x ones turned by
    ``tick_rotation``, at ``tick_fontsize``.
    """
    columns = list(dict.fromkeys(df[x])) if x_order is None else list(x_order)
    index = list(dict.fromkeys(df[y])) if y_order is None else list(y_order)
    matrix = _cell_matrix(df, x=x, y=y, value=value, columns=columns, index=index)
    mesh = ax.pcolormesh(
        np.arange(len(columns) + 1) - 0.5,
        np.arange(len(index) + 1) - 0.5,
        np.ma.masked_invalid(matrix),
        cmap=cmap,
        norm=norm,
        edgecolors=edgecolor,
        linewidth=linewidth,
    )
    ax.set_xlim(-0.5, len(columns) - 0.5)
    ax.set_ylim(len(index) - 0.5, -0.5)  # first row on top
    if fmt is not None:
        style = {"fontsize": 8, "ha": "center", "va": "center", **(text_style or {})}
        for (row, column), cell in np.ndenumerate(matrix):
            if np.isfinite(cell):
                tone = {} if "color" in style else {"color": _text_colour(mesh.to_rgba(cell))}
                ax.text(column, row, fmt.format(cell), **tone, **style)
    font = {} if tick_fontsize is None else {"fontsize": tick_fontsize}
    ax.set_xticks(
        range(len(columns)),
        [str(name) for name in columns],
        rotation=tick_rotation,
        ha="right" if 0 < tick_rotation < 90 else "center",
        **font,
    )
    ax.set_yticks(range(len(index)), [str(name) for name in index], **font)
    if xlabel is not None:
        ax.set_xlabel(xlabel)
    if ylabel is not None:
        ax.set_ylabel(ylabel)
    return ax
