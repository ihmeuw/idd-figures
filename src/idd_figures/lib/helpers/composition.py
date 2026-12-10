"""Composition helpers: three shares put on a ternary Axes' scale, or on its plane."""

from __future__ import annotations

__all__ = ["arrow_steps", "scale_shares", "ternary_xy"]


def scale_shares(df, *triples, total=1.0):
    """The rows with each triple of parts scaled to one sum.

    Does: divides each row's three parts by their sum and multiplies by
    ``total``, so that every triple sums to ``total``.

    Takes: ``df``, one row per point (or per arrow). Each of ``triples`` is a
    ``(top, left, right)`` triple of column names; an arrow has two, its tail
    and its head. ``total`` is the sum a ternary Axes puts its points on (its
    ``ternary_sum``: 1 unless the Axes was made with another).

    Returns: a copy of ``df`` with those columns scaled, the other columns and
    the row order as they were. A scatter on a ternary Axes does not need this
    (the Axes places a point by its shares of the row's sum); an arrow does,
    because the step from tail to head is only that when both ends are on the
    Axes' scale (:func:`arrow_steps` scales them and takes the step).

    Recommended in: the caller.
    """
    scaled = {}
    for triple in triples:
        parts = df[list(triple)].to_numpy(dtype="float64")
        parts = parts / parts.sum(axis=1, keepdims=True) * total
        scaled.update({name: parts[:, k] for k, name in enumerate(triple)})
    return df.assign(**scaled)


def arrow_steps(df, start, end, *, total=1.0, step=("step_top", "step_left", "step_right")):
    """The rows of arrows between two share points: each tail on scale, and the step to its head.

    Does: scales the two ends of each arrow to ``total`` (:func:`scale_shares`)
    and subtracts the tail from the head, part by part.

    Takes: ``df``, one row per arrow. ``start`` and ``end`` are the ``(top,
    left, right)`` column triples of the arrow's tail and head. ``total`` is the
    sum the ternary Axes puts its points on (its ``ternary_sum``: 1 unless the
    Axes was made with another). ``step`` names the three columns that are added.

    Returns: a copy of ``df`` with the columns of ``start`` and ``end`` scaled
    and the three ``step`` columns, the head less the tail. This is what
    :func:`idd_figures.lib.painters.composition.composition_arrows_panel`
    draws: an arrow from its tail over its step.

    Recommended in: the caller.
    """
    scaled = scale_shares(df, start, end, total=total)
    tails = scaled[list(start)].to_numpy(dtype="float64")
    heads = scaled[list(end)].to_numpy(dtype="float64")
    steps = heads - tails
    return scaled.assign(**{name: steps[:, k] for k, name in enumerate(step)})


def ternary_xy(ax, df, *, components, x="x", y="y"):
    """The rows with the place of their three shares on a ternary Axes' plane.

    Does: asks the ternary Axes where it puts each row's three shares (its own
    projection of them onto the plane).

    Takes: ``ax``, a ``projection="ternary"`` Axes. ``df``, one row per point.
    ``components`` is the ``(top, left, right)`` triple of column names. ``x``
    and ``y`` name the two columns that are added.

    Returns: a copy of ``df`` with ``x`` and ``y``, the point's data coordinates
    on ``ax``, for a mark that is placed by two coordinates:
    :func:`idd_figures.lib.painters.annotations.point_labels` writes a text
    beside the points of a
    :func:`idd_figures.lib.painters.composition.composition_panel` with them.

    Recommended in: the layout's cell, with ``on_axes`` (it takes the Axes).
    """
    plane = ax.transProjection.transform(df[list(components)].to_numpy(dtype="float64"))
    return df.assign(**{x: plane[:, 0], y: plane[:, 1]})
