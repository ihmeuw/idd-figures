"""Heatmap helpers: each cell's place on the Axes, and the tone of a text written on it."""

from __future__ import annotations

import numpy as np
import pandas as pd
from matplotlib.cm import ScalarMappable

from idd_figures.lib.frames import level_order

__all__ = ["heatmap_cells", "text_tones"]

_LUMINANCE = (0.299, 0.587, 0.114)  # the weights of red, green and blue


def _one_table(rows, *, x, y, x_order, y_order):
    """One table's cells: every listed row and column pair, with its place."""
    columns = level_order(rows[x], x_order)
    index = level_order(rows[y], y_order)
    column_at = pd.Index(columns).get_indexer(rows[x])
    row_at = pd.Index(index).get_indexer(rows[y])
    listed = (column_at >= 0) & (row_at >= 0)
    taken = np.zeros((len(index), len(columns)), dtype=int)
    np.add.at(taken, (row_at[listed], column_at[listed]), 1)
    if (taken > 1).any():
        row, column = np.argwhere(taken > 1)[0]
        msg = (
            f"more than one row for a cell ({x}={columns[column]!r}, {y}={index[row]!r}); a "
            f"heatmap has one row per {x!r} and {y!r} (for the panels of a facet, name their "
            "columns in by=)"
        )
        raise ValueError(msg)
    grid = pd.MultiIndex.from_product([index, columns], names=[y, x])
    cells = rows[listed].set_index([y, x]).reindex(grid).reset_index()[list(rows.columns)]
    column = np.tile(np.arange(len(columns)), len(index))
    row = np.repeat(np.arange(len(index) - 1, -1, -1), len(columns))
    return cells.assign(
        column=column,
        row=row,
        left=column - 0.5,
        right=column + 0.5,
        bottom=row - 0.5,
        top=row + 0.5,
    )


def heatmap_cells(df, *, x, y, x_order=None, y_order=None, by=None):
    """The cells of a table: one row per cell, with its place on the Axes.

    Does: gives each column of the table a position 0, 1, 2, ... from the left
    and each row a position from the top down, the first row highest (row ``k``
    of ``n`` at ``n - 1 - k``), so the table reads as a table without the y axis
    being turned over. A cell the frame has no row for is added, with its values
    missing.

    Takes: ``df``, tidy: ``x`` names the cell's column and ``y`` its row; a
    column and row pair has at most one row. The columns run in ``x_order`` and
    the rows in ``y_order``; either is the order of first appearance when None,
    and a row of ``df`` whose column or row is not listed is left out. ``by``
    names one or more columns whose groups are separate tables (the panels of a
    facet), each with its own columns and rows when the orders are None.

    Returns: one row per cell of each table, row by row from the top and column
    by column from the left, with ``column`` and ``row``, the whole-number
    positions of its centre on the x and the y axis, and ``left``, ``right``,
    ``bottom`` and ``top``, its four edges (half a unit to either side of the
    centre). This is what
    :func:`idd_figures.lib.painters.heatmap.heatmap_panel` draws; the names at
    those positions are :func:`idd_figures.lib.helpers.ticks.category_ticks`
    (with ``reverse=True`` for the rows).

    Recommended in: the caller.
    """
    options = {"x": x, "y": y, "x_order": x_order, "y_order": y_order}
    if by is None:
        return _one_table(df, **options)
    keys = [by] if isinstance(by, str) else list(by)
    tables = []
    for key, rows in df.groupby(keys, sort=False):
        table = _one_table(rows, **options)
        tables.append(table.assign(**dict(zip(keys, key, strict=True))))  # the added cells too
    if not tables:
        return _one_table(df, **options)  # no rows: the added columns, empty
    return pd.concat(tables, ignore_index=True)


def text_tones(
    df, *, value, cmap="viridis", norm=None, on_light="black", on_dark="white", dark_below=0.5
):
    """The tone of a text written on each coloured cell: dark on a light cell, light on a dark one.

    Does: finds the colour ``cmap`` and ``norm`` give each row's ``value`` and
    that colour's luminance (0.299 red + 0.587 green + 0.114 blue).

    Takes: ``df``, one row per cell, and the ``value`` column the cells are
    coloured by. ``cmap`` and ``norm`` are the ones the painter is given; with
    ``norm=None`` the colours span the values' own range, as the painter's do
    (a ``norm`` without limits is given that range, as matplotlib does when it
    draws). ``dark_below`` is the luminance under which a cell counts as dark.

    Returns: the rows with ``text_color``: ``on_light`` or ``on_dark``. A row
    whose value is missing gets ``on_light`` (its cell is empty).

    Recommended in: the caller.
    """
    values = np.ma.masked_invalid(df[value].to_numpy(dtype="float64"))
    tones = np.full(len(df), on_light, dtype=object)
    if values.count():
        mappable = ScalarMappable(norm=norm, cmap=cmap)
        mappable.set_array(values)
        mappable.autoscale_None()
        luminance = mappable.to_rgba(values)[:, :3] @ np.asarray(_LUMINANCE)
        tones[(luminance <= dark_below) & ~np.ma.getmaskarray(values)] = on_dark
    return df.assign(text_color=tones)
