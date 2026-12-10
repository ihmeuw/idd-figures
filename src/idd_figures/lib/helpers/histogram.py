"""Histogram helper: a sample counted into bins."""

from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = ["histogram_bins"]

_SCALES = ("linear", "log")


def _edges(values, bins, scale):
    """``bins`` for ``numpy.histogram``, spread on ``scale``.

    Edges, or the name of one of numpy's rules, are used as given. A number of
    bins on a linear scale is numpy's own (equal widths over the sample's
    range); on a log scale it is that many bins of equal width in log space,
    which needs every value positive.
    """
    if scale == "linear" or not isinstance(bins, (int, np.integer)):
        return bins
    low, high = float(values.min()), float(values.max())
    if low <= 0:
        msg = (
            "scale='log' and the sample has values that are not positive "
            f"(smallest: {low}); leave them out, or pass the bin edges"
        )
        raise ValueError(msg)
    if low == high:  # one distinct value: half a decade on each side, as numpy's +-0.5
        low, high = low / 10**0.5, high * 10**0.5
    return np.geomspace(low, high, int(bins) + 1)


def _one_sample(rows, *, value, weights, bins, density, scale):
    """The bins of one sample: a frame with ``left``, ``right`` and ``height``."""
    columns = [value] if weights is None else [value, weights]
    rows = rows[np.isfinite(rows[columns].to_numpy(dtype="float64")).all(axis=1)]
    if not len(rows):
        return pd.DataFrame({"left": [], "right": [], "height": []}, dtype="float64")
    values = rows[value].to_numpy(dtype="float64")
    heights, edges = np.histogram(
        values,
        bins=_edges(values, bins, scale),
        weights=None if weights is None else rows[weights].to_numpy(dtype="float64"),
        density=density,
    )
    return pd.DataFrame(
        {
            "left": edges[:-1].astype("float64"),
            "right": edges[1:].astype("float64"),
            "height": heights.astype("float64"),
        }
    )


def histogram_bins(df, *, value, weights=None, bins=30, density=False, scale="linear", by=None):
    """The bins of a histogram: one row per bin with its two edges and its height.

    Does: counts ``df[value]`` into bins (``numpy.histogram``). A row whose value
    or weight is missing or not finite is left out.

    Takes: ``df``, one row per observation. ``weights`` names a column that
    weights every row. ``bins`` is a number of bins over the sample's own range,
    the bin edges (values outside them are not counted; samples drawn on one
    axis need the same edges), or the name of one of numpy's rules. ``density``
    scales the heights to unit area. ``scale`` is the scale of the axis the
    histogram is drawn on, ``"linear"`` or ``"log"``: on ``"log"`` a number of
    bins is that many bins of equal width in log space, and a value that is not
    positive raises; on any other axis scale pass the edges. ``by`` names one or
    more columns; each of their groups is then binned as a sample of its own
    (a number of bins spans that group's own range) and the columns are kept,
    for the panels of a facet or samples laid over each other.

    Returns: a frame with ``left``, ``right`` and ``height`` (after the ``by``
    columns), the bins of a sample in order and adjoining. An empty sample has
    no rows. This is what :func:`idd_figures.lib.painters.histogram.histogram_panel`
    draws.

    Recommended in: the caller.
    """
    if scale not in _SCALES:
        msg = (
            f"scale must be one of {_SCALES}, got {scale!r}; for a histogram on another "
            "axis scale pass the bin edges and leave scale as it is"
        )
        raise ValueError(msg)
    options = {
        "value": value,
        "weights": weights,
        "bins": bins,
        "density": density,
        "scale": scale,
    }
    if by is None:
        return _one_sample(df, **options)
    keys = [by] if isinstance(by, str) else list(by)
    parts = []
    for key, rows in df.groupby(keys, sort=False):
        binned = _one_sample(rows, **options)
        for position, (column, level) in enumerate(zip(keys, key, strict=True)):
            binned.insert(position, column, level)
        parts.append(binned)
    if not parts:
        return pd.DataFrame(columns=[*keys, "left", "right", "height"])
    return pd.concat(parts, ignore_index=True)
