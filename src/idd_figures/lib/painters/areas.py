"""Area painter: bands between a bottom and a top over an ordered x.

One band per series: the area between the series' ``bottom`` and its ``top`` at
each x. A band takes its series' colour, or, with ``color_col``, a colour read
from a value through ``cmap`` and ``norm`` (one per band, or one per stretch
between two x values).

Math before it can draw: where each band starts and ends, the running sum of the
heights over the series: :func:`idd_figures.lib.helpers.areas.stack_bands`,
recommended in the caller. Shares that fill 0 to 1 are the caller's division
before that.

Data contract: one row per series and x value with the band's bottom and top,
the rows of a series in the order of x. Axes precondition: none. The painter
sets nothing on the Axes: the axis labels and the x margin are the cell's.
"""

from __future__ import annotations

from itertools import pairwise

import numpy as np
from matplotlib.collections import PolyCollection

from idd_figures.lib.frames import level_order
from idd_figures.lib.style import per_series

__all__ = ["areas_panel"]

_COLOR_BY = ("series", "segment")


def _stands_on_zero(bottoms):
    """Whether a band's bottom is zero at every x (it then keeps zero as the axis limit)."""
    return bool(len(bottoms)) and bool((bottoms == 0).all())


def _value_coloured_bands(ax, bands, *, color_col, color_by, style):
    """The bands as one ``PolyCollection`` coloured through ``cmap`` and ``norm``.

    ``bands`` is ``[(key, xs, bottoms, tops, tones)]``, one entry per series.
    """
    if color_by not in _COLOR_BY:
        msg = f"color_by must be one of {_COLOR_BY}, got {color_by!r}"
        raise ValueError(msg)
    polygons: list = []  # a quadrilateral per stretch, or an outline per band
    values: list = []
    on_zero = False
    for key, xs, bottoms, tops, tones in bands:
        if not np.issubdtype(xs.dtype, np.number):
            msg = f"with color_col, x must be numeric; got {xs.dtype}"
            raise TypeError(msg)
        on_zero = on_zero or _stands_on_zero(bottoms)
        if color_by == "segment":
            corners = zip(xs, bottoms, tops, strict=True)
            for (x_from, bottom_from, top_from), (x_to, bottom_to, top_to) in pairwise(corners):
                polygons.append(
                    [(x_from, bottom_from), (x_to, bottom_to), (x_to, top_to), (x_from, top_from)]
                )
            values.extend(tones[:-1])  # a stretch takes the value at its first x
            continue
        distinct = np.unique(tones[~np.isnan(tones)])
        if len(distinct) > 1:
            msg = (
                f"{color_col!r} takes {len(distinct)} values within the series {key!r}; "
                "color_by='series' needs one value per series (or use color_by='segment')"
            )
            raise ValueError(msg)
        outline = np.column_stack([xs, tops]), np.column_stack([xs, bottoms])[::-1]
        polygons.append(np.concatenate(outline))
        values.append(distinct[0] if len(distinct) else np.nan)
    collection = PolyCollection(polygons, edgecolors="face", **style)
    collection.set_array(np.asarray(values, dtype="float64"))
    if on_zero:
        collection.sticky_edges.y.append(0.0)  # type: ignore[union-attr]  # a list at run time
    ax.add_collection(collection)
    ax.autoscale_view()


def areas_panel(
    ax,
    df,
    *,
    x,
    hue,
    bottom="bottom",
    top="top",
    hue_order=None,
    colors=None,
    labels=None,
    alpha=None,
    linewidth=None,
    zorder=None,
    color_col=None,
    cmap="viridis",
    norm=None,
    color_by="series",
):
    """Draw the series of ``df`` as bands over ``x`` onto ``ax``; return ``ax``.

    ``df`` has one row per ``hue`` value and ``x`` value with the band's
    ``bottom`` and ``top`` there, as
    :func:`idd_figures.lib.helpers.areas.stack_bands` returns them; the rows of
    a series are in the order of ``x``. The bands are drawn in ``hue_order``
    (their first appearance in the rows when None; a value not listed is not
    drawn), as in :func:`lines.lines_panel`. ``colors``, ``labels`` and
    ``alpha`` are one value or a dict keyed by hue value.

    ``color_col`` colours the bands by a value through ``cmap`` and ``norm``
    instead: with ``color_by="series"`` each band is one colour (the column must
    hold one value per series), with ``"segment"`` each stretch between two x
    values takes the value at its start. The bands are then one collection with
    no legend entries; pass the same ``norm`` to ``ScalarMappable(norm, cmap)``
    for the colour bar. ``x`` must be numeric, ``alpha`` is one value, and
    ``colors`` / ``labels`` raise.

    ``linewidth`` is the width of each polygon's edge, drawn in its own colour.
    None is no edge, except with ``color_by="segment"``, where it is 0.3 points:
    that closes the hairlines antialiasing leaves between the stretches of a
    band (pass 0 for none). The x margin is the cell's (``axes_call("margins", x=0)``
    makes the bands reach the sides). A band whose bottom is zero throughout
    (the first of a stack) keeps zero as the axis limit, as a bar does.
    """
    if color_col is not None and (colors or labels):
        msg = (
            "color_col draws the bands as one value-coloured collection; colors and "
            "labels cannot be combined with it"
        )
        raise ValueError(msg)
    series = [(key, df[df[hue] == key]) for key in level_order(df[hue], hue_order)]
    level = {} if zorder is None else {"zorder": zorder}
    if color_col is not None:
        if isinstance(alpha, dict):
            msg = "with color_col, alpha is one value: the bands are one collection"
            raise TypeError(msg)
        if linewidth is None:
            linewidth = 0.3 if color_by == "segment" else 0.0
        style = {"cmap": cmap, "norm": norm, "alpha": alpha, "linewidths": linewidth, **level}
        bands = [
            (
                key,
                rows[x].to_numpy(),
                rows[bottom].to_numpy(dtype="float64"),
                rows[top].to_numpy(dtype="float64"),
                rows[color_col].to_numpy(dtype="float64"),
            )
            for key, rows in series
        ]
        _value_coloured_bands(ax, bands, color_col=color_col, color_by=color_by, style=style)
        return ax
    labels = labels if labels is not None else {}
    for key, rows in series:
        bottoms = rows[bottom].to_numpy(dtype="float64")
        band = ax.fill_between(
            rows[x].to_numpy(),
            bottoms,
            rows[top].to_numpy(dtype="float64"),
            color=per_series(colors, key),
            alpha=per_series(alpha, key),
            lw=linewidth or 0.0,
            label=labels.get(key, key) if isinstance(labels, dict) else labels,
            **level,
        )
        if _stands_on_zero(bottoms):
            band.sticky_edges.y.append(0.0)
    return ax
