"""Annotation painters: marks drawn over a panel's data.

Reference lines, interval segments, a text beside chosen points, a note in a
corner of the axes and a legend inside the axes. Each takes the Axes and the
data argument a grid cell passes, draws, and returns the Axes: a second call on
an Axes another painter drew on, or a layer of
:func:`idd_figures.lib.painters.layers.layers_panel`.

None of them sets a scale or an aspect. A legend inside the axes needs an
explicit ``loc``: ``"best"`` is matplotlib's automatic placement, which the house
rule excludes (DECISIONS 2026-08-02, "No automatic anything").
"""

from __future__ import annotations

import numpy as np

from idd_figures.lib.frames import flagged
from idd_figures.lib.style import ordered_legend, per_series

__all__ = ["axes_legend", "corner_text", "interval_bars", "point_labels", "reference_lines"]

# corner name -> (x, y) of that corner in axes fractions
_CORNERS = {
    "upper left": (0.0, 1.0),
    "upper right": (1.0, 1.0),
    "lower left": (0.0, 0.0),
    "lower right": (1.0, 0.0),
}


def reference_lines(
    ax,
    _data=None,
    *,
    h=(),
    v=(),
    identity=False,
    slopes=(),
    color="grey",
    linestyle="--",
    linewidth=0.8,
    alpha=None,
    zorder=1,
):
    """Draw reference lines onto ``ax`` in one style and return ``ax``.

    ``h`` and ``v`` are the positions (one value or several) of horizontal and
    vertical lines. ``identity`` draws y = x; ``slopes`` is ``(slope, intercept)``
    pairs. An identity or sloped line spans the axes and leaves the data limits
    alone, so it never widens the view; an ``h`` or ``v`` line widens the view to
    stay visible, as ``Axes.axhline`` does. Sloped lines need linear axes
    (matplotlib raises on a log axis); the identity line is drawn through two
    points and also holds on log axes. Lines in several styles are several calls.
    """
    style = {
        "color": color,
        "linestyle": linestyle,
        "linewidth": linewidth,
        "alpha": alpha,
        "zorder": zorder,
    }
    for position in np.atleast_1d(h):
        ax.axhline(position, **style)
    for position in np.atleast_1d(v):
        ax.axvline(position, **style)
    # An explicit transform tells Axes.axline that the anchor points are not data
    # to autoscale on; with the default they would enter the data limits.
    if identity:
        ax.axline((1.0, 1.0), (2.0, 2.0), transform=ax.transData, **style)
    for slope, intercept in slopes:
        ax.axline((0.0, intercept), slope=slope, transform=ax.transData, **style)
    return ax


def interval_bars(
    ax,
    df,
    *,
    x,
    y,
    xerr=None,
    yerr=None,
    where=None,
    hue=None,
    color="0.6",
    linewidth=0.8,
    linestyle="-",
    alpha=None,
    zorder=1.5,
    capsize=0,
):
    """Draw each row's interval as a segment through its point and return ``ax``.

    ``xerr`` and ``yerr`` are ``(lo, hi)`` column pairs holding the interval's two
    ENDS (not distances from the point): ``xerr`` draws from ``lo`` to ``hi`` at
    the row's ``y``, ``yerr`` from ``lo`` to ``hi`` at the row's ``x``. The point
    need not lie inside its interval, so the pair can also be the two ends of a
    dumbbell. ``where`` names a boolean column; only its true rows get a segment.
    ``capsize`` ends each segment with a cap reaching that many points to either
    side (0: no caps). ``color`` is one colour, or with ``hue`` (a column) a dict
    keyed by that column's values, so the segments can take the colours of the
    series they belong to.
    """
    rows = df if where is None else flagged(df, where)
    if hue is not None:
        for key, group in rows.groupby(hue, sort=False):
            interval_bars(
                ax,
                group,
                x=x,
                y=y,
                xerr=xerr,
                yerr=yerr,
                color=per_series(color, key),
                linewidth=linewidth,
                linestyle=linestyle,
                alpha=alpha,
                zorder=zorder,
                capsize=capsize,
            )
        return ax
    style = {
        "colors": color,
        "linewidths": linewidth,
        "linestyles": linestyle,
        "alpha": alpha,
        "zorder": zorder,
    }
    # A cap is the "|" / "_" marker, 2 * capsize points long, at each end of the segment.
    caps = {
        "s": (2 * capsize) ** 2,
        "color": color,
        "linewidths": linewidth,
        "alpha": alpha,
        "zorder": zorder,
    }
    if xerr is not None:
        ax.hlines(rows[y], rows[xerr[0]], rows[xerr[1]], **style)
        for end in xerr if capsize else ():
            ax.scatter(rows[end], rows[y], marker="|", **caps)
    if yerr is not None:
        ax.vlines(rows[x], rows[yerr[0]], rows[yerr[1]], **style)
        for end in yerr if capsize else ():
            ax.scatter(rows[x], rows[end], marker="_", **caps)
    return ax


def point_labels(
    ax,
    df,
    *,
    x,
    y,
    text,
    where=None,
    hue=None,
    offset=(2, 2),
    fontsize=6,
    color=None,
    **text_kwargs,
):
    """Write each row's ``text`` beside its point at (``x``, ``y``) and return ``ax``.

    ``where`` names a boolean column; only its true rows are labelled. ``offset``
    is the text's shift from the point in points, the same for every label:
    nothing here moves a label off another label or off a mark. Rows with a
    missing coordinate or a missing text are skipped. ``color`` is one colour,
    or with ``hue`` (a column) a dict keyed by that column's values, so a label
    can take the colour of the series its point belongs to. ``text_kwargs`` pass
    to ``Axes.annotate`` verbatim.
    """
    rows = df if where is None else flagged(df, where)
    rows = rows.dropna(subset=[x, y, text])
    tones = [color] * len(rows) if hue is None else [per_series(color, key) for key in rows[hue]]
    for x_value, y_value, value, tone in zip(rows[x], rows[y], rows[text], tones, strict=True):
        ax.annotate(
            str(value),
            (x_value, y_value),
            xytext=offset,
            textcoords="offset points",
            fontsize=fontsize,
            color=tone,
            **text_kwargs,
        )
    return ax


def corner_text(
    ax,
    _data=None,
    *,
    text,
    corner="upper left",
    pad=4,
    fontsize=7,
    color=None,
    **text_kwargs,
):
    """Write ``text`` in a corner of ``ax`` and return ``ax``.

    ``corner`` is ``"upper left"``, ``"upper right"``, ``"lower left"`` or
    ``"lower right"``; the text sits ``pad`` points inside it, aligned to it.
    ``text_kwargs`` pass to ``Axes.annotate`` verbatim.
    """
    if corner not in _CORNERS:
        msg = f"corner must be one of {sorted(_CORNERS)}, got {corner!r}"
        raise ValueError(msg)
    fx, fy = _CORNERS[corner]
    ax.annotate(
        text,
        (fx, fy),
        xycoords="axes fraction",
        xytext=(pad if fx == 0 else -pad, pad if fy == 0 else -pad),
        textcoords="offset points",
        ha="left" if fx == 0 else "right",
        va="bottom" if fy == 0 else "top",
        fontsize=fontsize,
        color=color,
        **text_kwargs,
    )
    return ax


def axes_legend(ax, _data=None, *, loc, handles=None, labels=None, frameon=False, **legend_kwargs):
    """Draw a legend inside ``ax`` at ``loc`` and return ``ax``.

    ``loc`` is required and explicit (``"upper left"``, ``"lower right"``, a
    point in axes fractions, ...); ``"best"`` raises. Without ``handles`` the
    entries are the labelled artists of ``ax``, repeats removed
    (:func:`idd_figures.lib.style.ordered_legend`); when there are none, nothing
    is drawn (an empty facet has no entries). With ``handles`` and ``labels``
    (what :func:`idd_figures.lib.style.legend_handles` returns) those are the
    entries. ``legend_kwargs`` pass to ``Axes.legend`` verbatim.

    A legend for a group of panels is a cell of the grid, not this
    (``idd_figures.lib.layouts.grids.legend``).
    """
    if isinstance(loc, (str, int)) and loc in ("best", 0):
        msg = (
            'loc="best" lets matplotlib choose the place; give an explicit loc '
            "(DECISIONS 2026-08-02, no automatic placement)"
        )
        raise ValueError(msg)
    if handles is None:
        handles, labels = ordered_legend(ax)
        if not handles:
            return ax
    elif labels is None:
        labels = [handle.get_label() for handle in handles]
    ax.legend(handles, labels, loc=loc, frameon=frameon, **legend_kwargs)
    return ax
