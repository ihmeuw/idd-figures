"""Hexbin helper: the rows of a frame counted in hexagonal bins of the plane."""

from __future__ import annotations

import numpy as np
import pandas as pd
from matplotlib.figure import Figure

__all__ = ["hexbin_bins"]

_SCALES = ("linear", "log")


def _on_scale(values, scale, name):
    """``values`` as the binning sees them: themselves, or their log10 on a log axis."""
    if scale == "linear":
        return values
    if len(values) and values.min() <= 0:
        msg = (
            f"{name}scale='log' and the column has values that are not positive "
            f"(smallest: {values.min()}); leave those rows out"
        )
        raise ValueError(msg)
    return np.log10(values)


def _one_sample(rows, *, x, y, gridsize, extent, mincnt, xscale, yscale):
    """The hexagons of one sample: a frame of vertices with ``bin`` and ``count``."""
    rows = rows[np.isfinite(rows[[x, y]].to_numpy(dtype="float64")).all(axis=1)]
    columns = {"bin": "int64", x: "float64", y: "float64", "count": "int64"}
    if not len(rows):
        return pd.DataFrame({name: pd.Series(dtype=kind) for name, kind in columns.items()})
    # matplotlib's own binning, on an Axes of a Figure that is never drawn: the bins
    # are then the ones Axes.hexbin makes, on a linear axis and on a log one (where
    # matplotlib also bins the log10 of the values).
    bins = (
        Figure()
        .add_subplot()
        .hexbin(
            _on_scale(rows[x].to_numpy(dtype="float64"), xscale, "x"),
            _on_scale(rows[y].to_numpy(dtype="float64"), yscale, "y"),
            gridsize=gridsize,
            extent=extent,
            mincnt=mincnt,
        )
    )
    centres = np.asarray(bins.get_offsets(), dtype="float64")
    # the seventh vertex of the path closes it
    hexagon = np.asarray(bins.get_paths()[0].vertices, dtype="float64")[:6]
    vertices = centres[:, None, :] + hexagon[None, :, :]
    if xscale == "log":
        vertices[:, :, 0] = 10.0 ** vertices[:, :, 0]
    if yscale == "log":
        vertices[:, :, 1] = 10.0 ** vertices[:, :, 1]
    counts = np.asarray(bins.get_array(), dtype="float64")
    return pd.DataFrame(
        {
            "bin": np.repeat(np.arange(len(centres), dtype="int64"), 6),
            x: vertices[:, :, 0].ravel(),
            y: vertices[:, :, 1].ravel(),
            "count": np.repeat(counts, 6).astype("int64"),
        }
    )


def hexbin_bins(
    df,
    *,
    x,
    y,
    gridsize=40,
    extent=None,
    mincnt=1,
    xscale="linear",
    yscale="linear",
    by=None,
):
    """The hexagonal bins of the (``x``, ``y``) plane: one row per vertex of each bin.

    Does: counts the rows of ``df`` in hexagonal bins, with matplotlib's own
    binning (the bins are the ones ``Axes.hexbin`` makes), and gives each bin as
    its six vertices. A row whose ``x`` or ``y`` is missing or not finite is left
    out.

    Takes: ``df``, one row per observation. ``gridsize`` is the number of
    hexagons across x, or an ``(nx, ny)`` pair. ``extent`` is ``(xmin, xmax,
    ymin, ymax)`` of the binned area (the sample's own range when None; samples
    drawn with the same bins need the same one). Bins with fewer than ``mincnt``
    rows are left out. ``xscale`` / ``yscale`` is the scale of the axis the bins
    are drawn on, ``"linear"`` or ``"log"``: on ``"log"`` the hexagons are
    regular in log space, a value that is not positive raises, and ``extent`` is
    in powers of ten for that axis (matplotlib's convention). ``by`` names one or
    more columns; each of their groups is then binned as a sample of its own and
    the columns are kept, for the panels of a facet.

    Returns: a frame with ``bin`` (the bin's number, unique in the frame), the
    vertex in columns named as ``x`` and ``y`` are, and ``count`` (the rows in
    the bin, repeated on its six rows), after the ``by`` columns. This is what
    :func:`idd_figures.lib.painters.polygons.polygons_panel` draws, with
    ``polygon="bin"`` and ``value="count"``.

    Recommended in: the caller.
    """
    for name, scale in (("xscale", xscale), ("yscale", yscale)):
        if scale not in _SCALES:
            msg = f"{name} must be one of {_SCALES}, got {scale!r}"
            raise ValueError(msg)
    options = {
        "x": x,
        "y": y,
        "gridsize": gridsize,
        "extent": extent,
        "mincnt": mincnt,
        "xscale": xscale,
        "yscale": yscale,
    }
    if by is None:
        return _one_sample(df, **options)
    keys = [by] if isinstance(by, str) else list(by)
    parts, numbered = [], 0
    for key, rows in df.groupby(keys, sort=False):
        binned = _one_sample(rows, **options)
        binned["bin"] += numbered
        numbered += binned["bin"].nunique()
        for position, (column, level) in enumerate(zip(keys, key, strict=True)):
            binned.insert(position, column, level)
        parts.append(binned)
    if not parts:
        return pd.DataFrame(columns=[*keys, "bin", x, y, "count"])
    return pd.concat(parts, ignore_index=True)
