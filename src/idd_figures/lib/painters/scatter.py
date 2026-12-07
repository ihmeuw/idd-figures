"""General scatter painter: size/colour encoding, intervals, reference lines, shaded region.

Absorbs the AROC scatter, the "left behind" quadrant scatter, and the background
scatter of the AID figures — they differ only in encodings (all parameters).

A dot per row is also the mark of three charts that need no painter of their own:
a dot with an interval per row (``xerr`` / ``yerr``), a dumbbell (two calls, the
joining segment being the ``xerr`` of one of them) and a jittered strip
(``jitter``; a second call with ``marker="_"`` and ``edgecolors=None`` marks each
strip's centre). On a categorical axis the positions are the categories' codes
(:func:`idd_figures.lib.colors.category_codes`) and the tick names are the caller's
``ax.set_xticks``.
"""

from __future__ import annotations

from collections.abc import Mapping

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.transforms import Bbox, blended_transform_factory

from idd_figures.lib.painters.annotations import interval_bars, point_labels, reference_lines

__all__ = ["plot_scatter", "scatter_panel"]

_SHADE_KEYS = {"x", "y", "color", "alpha", "text", "anchor", "text_style"}
_LINE_STYLE_KEYS = ("color", "linestyle", "linewidth", "zorder")
# anchor name -> (the rectangle's left side?, its lower side?)
_ANCHORS = {
    "lower left": (True, True),
    "lower right": (False, True),
    "upper left": (True, False),
    "upper right": (False, False),
}


def _resolve_size(size, df):
    """Resolve ``size`` to a scalar or per-point array.

    ``size`` may be None, a scalar, a column name, or ``(column, fn)`` where
    ``fn`` maps the column values to sizes (e.g. ``("pop", size_by_logpop)``).
    """
    if size is None:
        return None
    if isinstance(size, (int, float)):
        return size
    if isinstance(size, str):
        return df[size].to_numpy()
    if isinstance(size, tuple) and len(size) == 2:
        col, fn = size
        return fn(df[col])
    msg = "size must be None, a scalar, a column name, or (column, fn)"
    raise TypeError(msg)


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


def _draw_shade(ax, shade):
    """The highlighted rectangle of ``scatter_panel`` and its text."""
    unknown = set(shade) - _SHADE_KEYS
    if unknown:
        msg = f"shade: unknown keys {sorted(unknown)}; allowed: {sorted(_SHADE_KEYS)}"
        raise ValueError(msg)
    (x0, x1), (y0, y1) = shade["x"], shade["y"]
    open_sided = None in (x0, x1, y0, y1)
    style = {
        "facecolor": shade.get("color", "grey"),
        "alpha": shade.get("alpha", 0.15),
        "edgecolor": "none",
        "zorder": 0,
    }
    if open_sided:
        # add_artist, not add_patch: the placeholder bounds must not enter the data limits
        ax.add_artist(_OpenRectangle((x0, x1), (y0, y1), **style))
    else:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, **style))
    if "text" not in shade:
        return
    text_style = {"fontsize": 11, "color": "0.25", "zorder": 1, **shade.get("text_style", {})}
    anchor = shade.get("anchor")
    if anchor is None:
        if open_sided:
            msg = "shade: a rectangle with a None side has no centre; give 'anchor' for its text"
            raise ValueError(msg)
        ax.text(
            (x0 + x1) / 2,
            (y0 + y1) / 2,
            shade["text"],
            **{"ha": "center", "va": "center", **text_style},
        )
        return
    _shade_corner_text(ax, shade["text"], anchor, (x0, x1), (y0, y1), text_style)


def _shade_corner_text(ax, text, anchor, x_sides, y_sides, text_style):
    """The shade's text in the ``anchor`` corner of the rectangle, 4 points inside it.

    A closed side is a data coordinate and an open one is the axes' edge, so the
    text follows the rectangle wherever the limits end up.
    """
    if anchor not in _ANCHORS:
        msg = f"shade: anchor must be one of {sorted(_ANCHORS)}, got {anchor!r}"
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


def _jittered(df, x, y, jitter, seed):
    """``df`` with uniform noise added to its positions.

    ``jitter`` is the half-width of the noise in data units: one number for
    ``x``, or an ``(x, y)`` pair. ``seed`` fixes the draw.
    """
    jitter_x, jitter_y = jitter if isinstance(jitter, (tuple, list)) else (jitter, 0.0)
    rng = np.random.default_rng(seed)
    moved = {}
    if jitter_x:
        moved[x] = df[x] + rng.uniform(-jitter_x, jitter_x, len(df))
    if jitter_y:
        moved[y] = df[y] + rng.uniform(-jitter_y, jitter_y, len(df))
    return df.assign(**moved)


def _draw_ref_lines(ax, ref_lines):
    """``ref_lines``: one mapping of ``reference_lines`` arguments, or several.

    A vertical line is drawn at half opacity unless its mapping sets ``alpha``:
    that is how this painter has always drawn ``{"v": [...]}``.
    """
    if not ref_lines:
        return
    for one in [ref_lines] if isinstance(ref_lines, Mapping) else ref_lines:
        spec = dict(one)
        if "v" in spec and "alpha" not in spec:
            vertical = spec.pop("v")
            reference_lines(ax, **spec)
            style = {key: spec[key] for key in _LINE_STYLE_KEYS if key in spec}
            reference_lines(ax, v=vertical, alpha=0.5, **style)
        else:
            reference_lines(ax, **spec)


def scatter_panel(
    ax,
    df,
    *,
    x,
    y,
    size=None,
    s_default=30,
    color=None,
    hue=None,
    colors=None,
    alpha=None,
    edgecolors="black",
    linewidths=0.5,
    marker="o",
    label=None,
    zorder=2,
    ref_lines=None,
    shade=None,
    xlabel=None,
    ylabel=None,
    hue_order=None,
    missing_color=None,
    color_col=None,
    cmap="viridis",
    norm=None,
    xerr=None,
    yerr=None,
    err_style=None,
    jitter=None,
    seed=0,
    rasterized=False,
    text=None,
    text_where=None,
    text_style=None,
):
    """Draw a scatter onto ``ax`` and return ``ax``.

    ``size`` encodes marker size (see :func:`_resolve_size`).

    Colour is one of three encodings. ``color`` is one colour for every point.
    ``hue`` + ``colors`` (a dict) colours by group, one legend entry per group:
    the groups are drawn sorted, or in ``hue_order`` (then every listed value
    gets its entry, also when it has no rows here, and unlisted values are not
    drawn); a group that ``colors`` lacks takes ``missing_color``. ``color_col``
    colours each point by a value through ``cmap`` and ``norm``; pass the same
    ``norm`` to every call that shares a colour bar, and build the bar from
    ``ScalarMappable(norm, cmap)``.

    ``xerr`` / ``yerr`` are ``(lo, hi)`` column pairs holding each row's interval
    ENDS, drawn under the marks (``err_style``: the keyword arguments of
    :func:`annotations.interval_bars`). ``jitter`` adds uniform noise to the
    positions: a half-width in data units for x, or an ``(x, y)`` pair;
    ``seed`` fixes it. ``rasterized`` rasterizes the marks (tens of thousands of
    points in a vector file).

    ``text`` names a column written beside each point, for the rows where the
    boolean column ``text_where`` is true when that is given (``text_style``: the
    keyword arguments of :func:`annotations.point_labels`).

    ``ref_lines`` is a mapping of :func:`annotations.reference_lines` arguments
    (``{"h": [...], "v": [...]}``, ``identity``, ``slopes``, the line style), or
    a list of them for lines in several styles. A vertical line is drawn at half
    opacity unless its mapping sets ``alpha``.

    ``shade`` is ``{"x": (x0, x1), "y": (y0, y1), "color": ..., "alpha": ...,
    "text": ..., "anchor": ..., "text_style": {...}}`` for a highlighted
    rectangle. A side may be ``None``: the rectangle then runs to the axes' edge
    on that side, wherever the limits end up. The text is centred, or sits in the
    ``anchor`` corner of the rectangle (``"lower left"``, ``"lower right"``,
    ``"upper left"``, ``"upper right"``); a rectangle with a ``None`` side needs
    an ``anchor``.
    """
    if color_col is not None and hue is not None:
        msg = "color_col (a value through cmap and norm) and hue (a colour per group): give one"
        raise ValueError(msg)
    if shade is not None:
        _draw_shade(ax, shade)
    if jitter is not None:
        df = _jittered(df, x, y, jitter, seed)
    if xerr is not None or yerr is not None:
        interval_bars(
            ax, df, x=x, y=y, xerr=xerr, yerr=yerr, **{"zorder": zorder - 0.5, **(err_style or {})}
        )

    marks = {
        "alpha": alpha,
        "edgecolors": edgecolors,
        "linewidths": linewidths,
        "marker": marker,
        "zorder": zorder,
        "rasterized": rasterized,
    }
    if hue is not None and colors:
        if hue_order is None:
            groups = list(df.groupby(hue))
        else:
            groups = [(key, df[df[hue] == key]) for key in hue_order]
        for key, g in groups:
            sg = _resolve_size(size, g)
            ax.scatter(
                g[x],
                g[y],
                s=s_default if sg is None else sg,
                color=colors.get(key, missing_color),
                label=str(key),
                **marks,
            )
    else:
        s = _resolve_size(size, df)
        encoding = (
            {"color": color}
            if color_col is None
            else {"c": df[color_col], "cmap": cmap, "norm": norm}
        )
        ax.scatter(df[x], df[y], s=s_default if s is None else s, label=label, **encoding, **marks)

    _draw_ref_lines(ax, ref_lines)
    if text is not None:
        point_labels(ax, df, x=x, y=y, text=text, where=text_where, **(text_style or {}))
    if xlabel is not None:
        ax.set_xlabel(xlabel)
    if ylabel is not None:
        ax.set_ylabel(ylabel)
    return ax


def plot_scatter(df, *, ax=None, figsize=(8, 6), title=None, **opts):
    """Standalone one-painter layout for a scatter; returns the Axes."""
    if ax is None:
        _, ax = plt.subplots(figsize=figsize)
    scatter_panel(ax, df, **opts)
    if title is not None:
        ax.set_title(title)
    return ax
