"""General line / time-series painter (the canonical atom) + standalone layout.

Draws one or more lines over an ordered x, with an optional [lo, hi] band.
Reusable for any "series of <something> over an ordered axis" figure. Domain
enters only through column names, colours, and labels — all parameters. Never
makes a Figure, never saves, and sets nothing on the Axes: the axis labels, the
limits and the x margin are the cell's (``xlabel=``, ``ylabel=``,
``axes=[axes_call("margins", x=0.01)]``). The values are drawn as given: a unit
multiplier (``numbers.shared_scale``) is applied to the columns by the caller,
and a vertical reference line is ``reference_lines``.

Math before it can draw: the order of a line's points, when the rows are not
already in it: :func:`idd_figures.lib.helpers.order.sort_within` (recommended in
the caller). Data contract: tidy rows, one per point of a line, the points of a
line in the order they are joined, with the position in ``x``, the height in
``value``, optionally the two ends of a band and a column that says which line a
row belongs to. Axes precondition: none.

Per-mark appearance (colour, width, style, transparency, markers, band colour) is
a *painter* concern and lives here; fonts, ticks, rounding, titles, and placement
are *layout/caller* concerns set on the axes/figure around the painter.
"""

from __future__ import annotations

from itertools import pairwise

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection

from idd_figures.lib.frames import level_order
from idd_figures.lib.style import per_series

__all__ = ["lines_panel", "plot_lines"]


def _band_step(drawstyle):
    """The ``fill_between`` step that follows a line's draw style (None: no steps)."""
    if drawstyle is None or not drawstyle.startswith("steps"):
        return None
    return drawstyle.removeprefix("steps-") if "-" in drawstyle else "pre"


def _refuse_with_color_col(options):
    """``color_col`` draws every series as one collection coloured by value.

    Options that need a line of their own, or that give a colour, cannot hold
    then; setting one raises instead of being dropped.
    """
    given = [name for name, value in options.items() if value]
    if given:
        msg = (
            f"color_col draws the series as one value-coloured collection; {given} "
            "cannot be combined with it (draw those with a second lines_panel call)"
        )
        raise ValueError(msg)


def _value_coloured_lines(ax, series, *, x, value, color_col, color_by, style):
    """Every series as one ``LineCollection`` coloured through ``cmap`` and ``norm``."""
    if color_by not in ("series", "segment"):
        msg = f"color_by must be 'series' or 'segment', got {color_by!r}"
        raise ValueError(msg)
    for name in ("alpha", "zorder"):
        if isinstance(style[name], dict):
            msg = f"with color_col, {name} is one value: the series are one collection"
            raise TypeError(msg)
    segments: list = []
    values: list = []
    widths: list = []
    dashes: list = []
    for key, g in series:
        points = np.column_stack(
            [g[x].to_numpy(dtype="float64"), g[value].to_numpy(dtype="float64")]
        )
        tones = g[color_col].to_numpy(dtype="float64")
        if color_by == "segment":
            pieces = [np.asarray(pair) for pair in pairwise(points)]  # each point to the next
            piece_values = tones[:-1]
        else:
            distinct = np.unique(tones[~np.isnan(tones)])
            if len(distinct) > 1:
                msg = (
                    f"{color_col!r} takes {len(distinct)} values within the series {key!r}; "
                    "color_by='series' needs one value per series (or use color_by='segment')"
                )
                raise ValueError(msg)
            pieces = [points]
            piece_values = distinct if len(distinct) else [np.nan]
        segments.extend(pieces)
        values.extend(piece_values)
        widths.extend(per_series(style["lw"], key) for _ in pieces)
        dashes.extend(per_series(style["linestyle"], key) or "-" for _ in pieces)
    collection = LineCollection(
        segments,
        cmap=style["cmap"],
        norm=style["norm"],
        linewidths=widths,
        linestyles=dashes,
        alpha=style["alpha"],
        zorder=2 if style["zorder"] is None else style["zorder"],  # 2: where a line sits
    )
    collection.set_array(np.asarray(values, dtype="float64"))
    ax.add_collection(collection)
    ax.autoscale_view()


def lines_panel(
    ax,
    df,
    *,
    x="x",
    value="value",
    lo=None,
    hi=None,
    hue=None,
    hue_order=None,
    colors=None,
    labels=None,
    show_ci=True,
    lw=1.7,
    linestyle=None,
    alpha=None,
    marker=None,
    markersize=None,
    band_color=None,
    band_alpha=0.22,
    drawstyle=None,
    zorder=None,
    band_zorder=None,
    color_col=None,
    cmap="viridis",
    norm=None,
    color_by="series",
):
    """Draw line(s) onto ``ax`` and return ``ax``.

    ``df`` is tidy rows for one panel. With ``hue`` set, one line is drawn per
    value of that column, in ``hue_order`` (their first appearance in the rows when
    None); ``colors`` / ``labels`` are
    dicts keyed by hue value. The values are drawn as given.

    Per-mark appearance knobs — ``colors``, ``lw``, ``linestyle``, ``alpha``,
    ``marker``, ``markersize``, ``band_color``, ``band_alpha``, ``drawstyle``,
    ``zorder``, ``band_zorder`` — each accept either a single value (applied to every series) or
    a dict keyed by hue value. ``band_color`` defaults to the line colour.
    ``drawstyle`` is matplotlib's (``"steps-post"`` for a step line; the band
    steps with it). Every band is drawn before the first line: without a
    ``zorder`` a band sits under the lines (matplotlib's levels for a filled area
    and for a line), and with one it takes its line's level and stays under the
    lines of that level by being drawn first. ``band_zorder`` gives a band a
    level of its own.

    The points of a series are joined in the rows' order: the painter does not
    sort. Rows that are not in the order of ``x`` are put in it by the caller
    (``sort_within(df, x, within=hue)``,
    :func:`idd_figures.lib.helpers.order.sort_within`); a path that doubles back
    is drawn as its rows run.

    ``color_col`` colours the lines by a value through ``cmap`` and ``norm``
    instead of by series: with ``color_by="series"`` each series is one colour
    (the column must hold one value per series), with ``"segment"`` each stretch
    between two points takes the value at its start. The lines are then one
    collection with no legend entries; pass the same ``norm`` to
    ``ScalarMappable(norm, cmap)`` for the colour bar. ``x`` must be numeric.
    Bands, markers, ``colors``, ``labels`` and ``drawstyle`` raise with
    ``color_col``.
    """
    if color_col is not None:
        _refuse_with_color_col(
            {
                "colors": colors,
                "drawstyle": drawstyle,
                "labels": labels,
                "lo/hi band": show_ci and lo and hi,
                "marker": marker,
                "markersize": markersize,
            }
        )
    colors = colors if colors is not None else {}
    labels = labels or {}

    if hue is None:
        series = [(None, df)]
    else:
        series = [(s, df[df[hue] == s]) for s in level_order(df[hue], hue_order)]
    series = [(s, g) for s, g in series if len(g)]

    if color_col is not None:
        _value_coloured_lines(
            ax,
            series,
            x=x,
            value=value,
            color_col=color_col,
            color_by=color_by,
            style={
                "cmap": cmap,
                "norm": norm,
                "lw": lw,
                "linestyle": linestyle,
                "alpha": alpha,
                "zorder": zorder,
            },
        )
        series = []

    # A z-order is passed only when one is given: zorder=None is NOT matplotlib's
    # default for a band (fill_between(zorder=None) draws it at 0, the default is 1).
    levels: dict = {}
    band_levels: dict = {}
    for s, _ in series:
        given = per_series(zorder, s)
        levels[s] = {} if given is None else {"zorder": given}
        under = per_series(band_zorder, s)
        band_levels[s] = levels[s] if under is None else {"zorder": under}

    # The bands first, then the lines: a band given its line's z-order is under the
    # lines because it was drawn before them.
    for s, g in series:
        if show_ci and lo and hi and g[lo].notna().any():
            ax.fill_between(
                g[x],
                g[lo],
                g[hi],
                color=per_series(band_color, s) or per_series(colors, s),
                alpha=per_series(band_alpha, s),
                lw=0,
                step=_band_step(per_series(drawstyle, s)),
                **band_levels[s],
            )
    for s, g in series:
        color = per_series(colors, s)
        lab = labels.get(s, s) if isinstance(labels, dict) else labels
        style = per_series(drawstyle, s)
        ax.plot(
            g[x],
            g[value],
            color=color,
            lw=per_series(lw, s),
            linestyle=per_series(linestyle, s) or "-",
            alpha=per_series(alpha, s),
            marker=per_series(marker, s),
            markersize=per_series(markersize, s),
            drawstyle=style or "default",
            label=lab,
            **levels[s],
        )
    return ax


def plot_lines(
    df,
    *,
    ax=None,
    figsize=(8, 5),
    title=None,
    xlabel=None,
    ylabel=None,
    x_margin=0.01,
    sort=True,
    **opts,
):
    """A line figure of one panel; returns the Axes. The caller owns IO.

    Makes the Axes (unless ``ax`` is given), calls ``lines_panel`` with ``opts``
    and, as the figure function (a caller), does what the painter does not: it
    puts each series' rows in the order of ``x`` (``sort``;
    :func:`idd_figures.lib.helpers.order.sort_within`, the series keeping the
    order they first appear in; ``sort=False`` joins the rows as they run), and
    sets the ``title``, the axis labels (``xlabel``, ``ylabel``) and the x
    margin (``x_margin``; None leaves the Axes' margin alone).
    """
    from idd_figures.lib.helpers.order import sort_within

    if sort:
        df = sort_within(df, opts.get("x", "x"), within=opts.get("hue"))
    if ax is None:
        _, ax = plt.subplots(figsize=figsize)
    lines_panel(ax, df, **opts)
    if xlabel is not None:
        ax.set_xlabel(xlabel)
    if ylabel is not None:
        ax.set_ylabel(ylabel)
    if x_margin is not None:
        ax.margins(x=x_margin)
    if title is not None:
        ax.set_title(title)
    return ax
