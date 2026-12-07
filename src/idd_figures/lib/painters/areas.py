"""Area painter: series stacked as bands over an ordered x.

The frame is tidy, as for :func:`lines.lines_panel`: one row per series and x
value, with the band's height in ``value``. The bands stack from zero in the
series' order. A band takes its series' colour, or, with ``color_col``, a colour
read from a value through ``cmap`` and ``norm`` (one per band, or one per stretch
between two x values). Shares that fill 0 to 1 are the caller's division; the
painter stacks what it is given.
"""

from __future__ import annotations

import numpy as np
from matplotlib.collections import PolyCollection

from idd_figures.lib.style import per_series

__all__ = ["areas_panel"]

_COLOR_BY = ("series", "segment")


def _series_matrix(rows, *, column, shape, row_at, column_at):
    """``rows[column]`` as an (x by series) matrix."""
    matrix = np.full(shape, np.nan)
    matrix[row_at, column_at] = rows[column].to_numpy(dtype="float64")
    return matrix


def _stack(df, *, x, value, hue, hue_order, color_col):
    """The x values, series keys, band heights and (with ``color_col``) band values.

    Every series needs exactly one row at every x: a stack with a hole has no
    defined shape, so a missing or repeated row raises.
    """
    order = list(hue_order) if hue_order is not None else sorted(df[hue].dropna().unique())
    rows = df[df[hue].isin(order)]
    xs, row_at = np.unique(rows[x].to_numpy(), return_inverse=True)
    column_at = rows[hue].map({key: k for k, key in enumerate(order)}).to_numpy(dtype=int)
    shape = (len(xs), len(order))
    seen = np.zeros(shape, dtype=int)
    np.add.at(seen, (row_at, column_at), 1)
    if (seen != 1).any():
        at, k = np.argwhere(seen != 1)[0]
        msg = (
            f"series {order[k]!r} has {seen[at, k]} rows at {x}={xs[at]!r}; a stack needs "
            "exactly one row per series and x (give an absent part the value 0)"
        )
        raise ValueError(msg)
    lay = {"shape": shape, "row_at": row_at, "column_at": column_at}
    heights = _series_matrix(rows, column=value, **lay)
    if not (heights >= 0).all():  # also catches NaN
        msg = f"{value!r} holds a missing or negative value; bands stack heights of zero or more"
        raise ValueError(msg)
    tones = None if color_col is None else _series_matrix(rows, column=color_col, **lay)
    return xs, order, heights, tones


def _value_coloured_bands(ax, xs, bottoms, tops, tones, *, order, color_col, color_by, style):
    """The bands as one ``PolyCollection`` coloured through ``cmap`` and ``norm``."""
    if color_by not in _COLOR_BY:
        msg = f"color_by must be one of {_COLOR_BY}, got {color_by!r}"
        raise ValueError(msg)
    if not np.issubdtype(xs.dtype, np.number):
        msg = f"with color_col, x must be numeric; got {xs.dtype}"
        raise TypeError(msg)
    polygons: list = []  # a quadrilateral per stretch, or an outline per band
    values: list = []
    for k, key in enumerate(order):
        if color_by == "segment":
            for i in range(len(xs) - 1):
                polygons.append(
                    [
                        (xs[i], bottoms[i, k]),
                        (xs[i + 1], bottoms[i + 1, k]),
                        (xs[i + 1], tops[i + 1, k]),
                        (xs[i], tops[i, k]),
                    ]
                )
                values.append(tones[i, k])
            continue
        distinct = np.unique(tones[~np.isnan(tones[:, k]), k])
        if len(distinct) > 1:
            msg = (
                f"{color_col!r} takes {len(distinct)} values within the series {key!r}; "
                "color_by='series' needs one value per series (or use color_by='segment')"
            )
            raise ValueError(msg)
        outline = np.column_stack([xs, tops[:, k]]), np.column_stack([xs, bottoms[:, k]])[::-1]
        polygons.append(np.concatenate(outline))
        values.append(distinct[0] if len(distinct) else np.nan)
    collection = PolyCollection(polygons, edgecolors="face", **style)
    collection.set_array(np.asarray(values, dtype="float64"))
    collection.sticky_edges.y.append(0.0)  # type: ignore[union-attr]  # a list at run time
    ax.add_collection(collection)
    ax.autoscale_view()


def areas_panel(
    ax,
    df,
    *,
    x,
    value,
    hue,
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
    x_margin=0.0,
    xlabel=None,
    ylabel=None,
):
    """Draw the series of ``df`` as bands stacked over ``x`` onto ``ax``; return ``ax``.

    ``df`` is tidy: one row per ``hue`` value and ``x`` value with the band's
    height in ``value`` (zero or more). The bands stack from zero in
    ``hue_order`` (sorted when None; a value not listed is not drawn), as in
    :func:`lines.lines_panel`. ``colors``, ``labels`` and ``alpha`` are one value
    or a dict keyed by hue value. Every series needs one row at every x.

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
    band (pass 0 for none). ``x_margin`` is the x margin set on the axes (the bands
    reach the sides at 0); None leaves it alone. The stack stands on zero, which
    the axis keeps as its limit.
    """
    if color_col is not None and (colors or labels):
        msg = (
            "color_col draws the bands as one value-coloured collection; colors and "
            "labels cannot be combined with it"
        )
        raise ValueError(msg)
    xs, order, heights, tones = _stack(
        df, x=x, value=value, hue=hue, hue_order=hue_order, color_col=color_col
    )
    tops = np.cumsum(heights, axis=1)
    bottoms = tops - heights
    level = {} if zorder is None else {"zorder": zorder}
    if color_col is not None:
        if isinstance(alpha, dict):
            msg = "with color_col, alpha is one value: the bands are one collection"
            raise TypeError(msg)
        if linewidth is None:
            linewidth = 0.3 if color_by == "segment" else 0.0
        style = {"cmap": cmap, "norm": norm, "alpha": alpha, "linewidths": linewidth, **level}
        _value_coloured_bands(
            ax,
            xs,
            bottoms,
            tops,
            tones,
            order=order,
            color_col=color_col,
            color_by=color_by,
            style=style,
        )
    else:
        labels = labels if labels is not None else {}
        for k, key in enumerate(order):
            band = ax.fill_between(
                xs,
                bottoms[:, k],
                tops[:, k],
                color=per_series(colors, key),
                alpha=per_series(alpha, key),
                lw=linewidth or 0.0,
                label=labels.get(key, key) if isinstance(labels, dict) else labels,
                **level,
            )
            if k == 0:
                band.sticky_edges.y.append(0.0)
    if x_margin is not None:
        ax.margins(x=x_margin)
    if xlabel is not None:
        ax.set_xlabel(xlabel)
    if ylabel is not None:
        ax.set_ylabel(ylabel)
    return ax
