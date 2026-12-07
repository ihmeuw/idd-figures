"""General line / time-series painter (the canonical atom) + standalone layout.

Draws one or more lines over an ordered x, with an optional [lo, hi] band and an
optional anchor vline. Reusable for any "series of <something> over an ordered
axis" figure. Domain enters only through column names, colours, and labels — all
parameters. Never makes a Figure, never saves; sets only its own axis labels.

Per-mark appearance (colour, width, style, transparency, markers, band colour) is
a *painter* concern and lives here; fonts, ticks, rounding, titles, and placement
are *layout/caller* concerns set on the axes/figure around the painter.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection

from idd_figures.lib.numbers import resolve_scale

__all__ = ["lines_panel", "plot_lines"]


def _per(value, key):
    """Resolve a per-series style arg: ``dict`` -> ``value[key]``, else ``value``.

    Lets every style knob accept either one value (applied to all series) or a dict
    keyed by hue value.
    """
    if isinstance(value, dict):
        return value.get(key)
    return value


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
    given = sorted(name for name, value in options.items() if value)
    if given:
        msg = (
            f"color_col draws the series as one value-coloured collection; {given} "
            "cannot be combined with it (draw those with a second lines_panel call)"
        )
        raise ValueError(msg)


def _value_coloured_lines(ax, series, *, x, value, scale, color_col, color_by, style):
    """Every series as one ``LineCollection`` coloured through ``cmap`` and ``norm``."""
    if color_by not in ("series", "segment"):
        msg = f"color_by must be 'series' or 'segment', got {color_by!r}"
        raise ValueError(msg)
    for name in ("alpha", "zorder"):
        if isinstance(style[name], dict):
            msg = f"with color_col, {name} is one value: the series are one collection"
            raise TypeError(msg)
    segments, values, widths, dashes = [], [], [], []
    for key, g in series:
        points = np.column_stack(
            [g[x].to_numpy(dtype="float64"), g[value].to_numpy(dtype="float64") * scale]
        )
        tones = g[color_col].to_numpy(dtype="float64")
        if color_by == "segment":
            pieces = [points[k : k + 2] for k in range(len(points) - 1)]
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
        widths.extend([_per(style["lw"], key)] * len(pieces))
        dashes.extend([_per(style["linestyle"], key) or "-"] * len(pieces))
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
    value_scale=None,
    ylabel=None,
    xlabel=None,
    anchor=None,
    show_ci=True,
    lw=1.7,
    linestyle=None,
    alpha=None,
    marker=None,
    markersize=None,
    band_color=None,
    band_alpha=0.22,
    sort=True,
    drawstyle=None,
    zorder=None,
    x_margin=0.01,
    color_col=None,
    cmap="viridis",
    norm=None,
    color_by="series",
):
    """Draw line(s) onto ``ax`` and return ``ax``.

    ``df`` is tidy rows for one panel. With ``hue`` set, one line is drawn per
    value of that column (order via ``hue_order``); ``colors`` / ``labels`` are
    dicts keyed by hue value. ``value_scale`` (see :func:`numbers.resolve_scale`)
    multiplies plotted values and appends a unit suffix to ``ylabel``.

    Per-mark appearance knobs — ``colors``, ``lw``, ``linestyle``, ``alpha``,
    ``marker``, ``markersize``, ``band_color``, ``band_alpha``, ``drawstyle``,
    ``zorder`` — each accept either a single value (applied to every series) or
    a dict keyed by hue value. ``band_color`` defaults to the line colour.
    ``drawstyle`` is matplotlib's (``"steps-post"`` for a step line; the band
    steps with it). A series' band sits one z-order level under its line.

    ``sort=False`` draws each series in the rows' order instead of by ``x``.
    ``x_margin`` is the x margin set on the axes; ``None`` leaves it alone.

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
                "lo/hi band": show_ci and lo and hi,
                "colors": colors,
                "labels": labels,
                "marker": marker,
                "markersize": markersize,
                "drawstyle": drawstyle,
            }
        )
    colors = colors if colors is not None else {}
    labels = labels or {}
    scale, suffix = resolve_scale(value_scale, df[value])

    if hue is None:
        series = [(None, df)]
    else:
        order = hue_order if hue_order is not None else sorted(df[hue].dropna().unique())
        series = [(s, df[df[hue] == s]) for s in order]
    series = [(s, g.sort_values(x) if sort else g) for s, g in series if len(g)]

    if color_col is not None:
        _value_coloured_lines(
            ax,
            series,
            x=x,
            value=value,
            scale=scale,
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

    for s, g in series:
        color = _per(colors, s)
        lab = labels.get(s, s) if isinstance(labels, dict) else labels
        line_zorder = _per(zorder, s)
        style = _per(drawstyle, s)
        # A z-order is passed only when one is given: zorder=None is NOT matplotlib's
        # default for a band (fill_between(zorder=None) draws it at 0, the default is 1).
        line_level = {} if line_zorder is None else {"zorder": line_zorder}
        band_level = {} if line_zorder is None else {"zorder": line_zorder - 1}
        if show_ci and lo and hi and g[lo].notna().any():
            ax.fill_between(
                g[x],
                g[lo] * scale,
                g[hi] * scale,
                color=_per(band_color, s) or color,
                alpha=_per(band_alpha, s),
                lw=0,
                step=_band_step(style),
                **band_level,
            )
        ax.plot(
            g[x],
            g[value] * scale,
            color=color,
            lw=_per(lw, s),
            linestyle=_per(linestyle, s) or "-",
            alpha=_per(alpha, s),
            marker=_per(marker, s),
            markersize=_per(markersize, s),
            drawstyle=style or "default",
            label=lab,
            **line_level,
        )

    if anchor is not None:
        ax.axvline(anchor, color="grey", ls=":", lw=0.8)
    if x_margin is not None:
        ax.margins(x=x_margin)
    if xlabel is not None:
        ax.set_xlabel(xlabel)
    if ylabel is not None:
        ax.set_ylabel(ylabel + suffix)
    return ax


def plot_lines(df, *, ax=None, figsize=(8, 5), title=None, **opts):
    """Standalone one-painter layout. Returns the Axes (so it also works as a
    painter when an ``ax`` is supplied). The caller owns IO."""
    if ax is None:
        _, ax = plt.subplots(figsize=figsize)
    lines_panel(ax, df, **opts)
    if title is not None:
        ax.set_title(title)
    return ax
