"""Annotation painters: marks drawn over a panel's data.

Reference lines, a shaded rectangle, interval segments, a text beside chosen
points, a note in a corner of the axes and a legend inside the axes. Each takes the Axes and the
data argument a grid cell passes, draws, and returns the Axes: a second call on
an Axes another painter drew on (a further ``paint(...)`` in a cell's list).

Math before they can draw: none. The positions and texts are values the caller
passes (a median, a threshold, the lines a beeswarm is fitted to from
:func:`idd_figures.lib.helpers.beeswarm.beeswarm_margins`). Data contract: values
as arguments, or one row per mark. Axes precondition: none.

None of them sets a scale or an aspect. A legend inside the axes needs an
explicit ``loc``: ``"best"`` is matplotlib's automatic placement, which the house
rule excludes (DECISIONS 2026-08-02, "No automatic anything").
"""

from __future__ import annotations

import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.transforms import Bbox, blended_transform_factory

from idd_figures.lib.frames import flagged
from idd_figures.lib.style import ordered_legend, per_series

__all__ = [
    "axes_legend",
    "corner_text",
    "interval_bars",
    "point_labels",
    "reference_lines",
    "shaded_region",
]

# anchor name -> (the rectangle's left side?, its lower side?)
_ANCHORS = {
    "lower left": (True, True),
    "lower right": (False, True),
    "upper left": (True, False),
    "upper right": (False, False),
}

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


class _OpenRectangle(Rectangle):
    """A rectangle whose ``None`` sides sit on the axes' view limits when it is drawn.

    The open sides are read at draw time, not when the painter runs, so the
    rectangle stays right when a later painter call, a shared axis or the caller
    moves the limits.
    """

    def __init__(self, x_sides, y_sides, **kwargs):
        super().__init__((0.0, 0.0), 1.0, 1.0, **kwargs)
        self._x_sides = tuple(x_sides)
        self._y_sides = tuple(y_sides)

    def get_bbox(self):
        axes = self.axes
        if axes is None:  # not on an Axes: there are no view limits to read
            return super().get_bbox()
        x_low, x_high = sorted(axes.get_xlim())
        y_low, y_high = sorted(axes.get_ylim())
        x0, x1 = self._x_sides
        y0, y1 = self._y_sides
        return Bbox.from_extents(
            x_low if x0 is None else x0,
            y_low if y0 is None else y0,
            x_high if x1 is None else x1,
            y_high if y1 is None else y1,
        )


def shaded_region(
    ax,
    _data=None,
    *,
    x,
    y,
    color="grey",
    alpha=0.15,
    text=None,
    anchor=None,
    text_style=None,
    zorder=0,
):
    """Shade a rectangle of the panel, with an optional text; return ``ax``.

    ``x`` and ``y`` are the rectangle's ``(low, high)`` sides in data units. A
    side may be ``None``: the rectangle then runs to the axes' edge on that side,
    wherever the limits end up (the open sides are read when the figure is
    drawn), and it stays out of the data limits. A closed rectangle enters them,
    as any patch does. ``color`` and ``alpha`` fill it; it has no edge and sits
    at ``zorder``, under the marks.

    ``text`` is centred in the rectangle, or sits in its ``anchor`` corner
    (``"lower left"``, ``"lower right"``, ``"upper left"``, ``"upper right"``), 4
    points inside; a rectangle with a ``None`` side needs an ``anchor``.
    ``text_style`` are ``Axes.text`` options over the default (11 points, dark
    grey, one z-order level over the rectangle).
    """
    (x0, x1), (y0, y1) = x, y
    open_sided = None in (x0, x1, y0, y1)
    style = {"facecolor": color, "alpha": alpha, "edgecolor": "none", "zorder": zorder}
    if open_sided:
        # add_artist, not add_patch: the placeholder bounds must not enter the data limits
        ax.add_artist(_OpenRectangle((x0, x1), (y0, y1), **style))
    else:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, **style))
    if text is None:
        return ax
    look = {"fontsize": 11, "color": "0.25", "zorder": zorder + 1, **(text_style or {})}
    if anchor is None:
        if open_sided:
            msg = (
                "shaded_region: a rectangle with a None side has no centre; "
                "give 'anchor' for its text"
            )
            raise ValueError(msg)
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, text, **{"ha": "center", "va": "center", **look})
        return ax
    _shade_corner_text(ax, text, anchor, (x0, x1), (y0, y1), look)
    return ax


def _shade_corner_text(ax, text, anchor, x_sides, y_sides, text_style):
    """The shade's text in the ``anchor`` corner of the rectangle, 4 points inside it.

    A closed side is a data coordinate and an open one is the axes' edge, so the
    text follows the rectangle wherever the limits end up.
    """
    if anchor not in _ANCHORS:
        msg = f"shaded_region: anchor must be one of {sorted(_ANCHORS)}, got {anchor!r}"
        raise ValueError(msg)
    left, lower = _ANCHORS[anchor]
    x_side = x_sides[0] if left else x_sides[1]
    y_side = y_sides[0] if lower else y_sides[1]
    coords = blended_transform_factory(
        ax.transAxes if x_side is None else ax.transData,
        ax.transAxes if y_side is None else ax.transData,
    )
    position = (
        (0.0 if left else 1.0) if x_side is None else x_side,
        (0.0 if lower else 1.0) if y_side is None else y_side,
    )
    options = {
        "xytext": (4 if left else -4, 4 if lower else -4),
        "ha": "left" if left else "right",
        "va": "bottom" if lower else "top",
        **text_style,
    }
    ax.annotate(text, position, xycoords=coords, textcoords="offset points", **options)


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
