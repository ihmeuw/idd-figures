"""General scatter painter: size and colour encodings of a dot per row.

Absorbs the AROC scatter, the "left behind" quadrant scatter, and the background
scatter of the AID figures — they differ only in encodings (all parameters).

A dot per row is also the mark of three charts that need no painter of their own,
each a few calls on one Axes (the layers of a ``layers_panel`` cell in a grid):
a dot with an interval per row (:func:`annotations.interval_bars`, then the
dots), a dumbbell (``interval_bars`` between the two ends, then a call per end)
and a jittered strip (``jitter``; a second call with ``marker="_"`` and
``edgecolors=None`` marks each strip's centre). A text beside chosen points is
:func:`annotations.point_labels`, a reference line :func:`annotations.reference_lines`
and a shaded rectangle :func:`annotations.shaded_region`; ``plot_scatter``, the
standalone figure function, makes those calls for its ``ref_lines`` and
``shade`` arguments. On a categorical axis the positions are the
categories' codes (:func:`idd_figures.lib.colors.category_codes`) and the tick
names are the caller's ``ax.set_xticks``.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

from idd_figures.lib.frames import level_order
from idd_figures.lib.painters.annotations import reference_lines, shaded_region

__all__ = ["plot_scatter", "scatter_panel"]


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
    xlabel=None,
    ylabel=None,
    hue_order=None,
    missing_color=None,
    color_col=None,
    cmap="viridis",
    norm=None,
    jitter=None,
    seed=0,
    rasterized=False,
):
    """Draw a scatter onto ``ax`` and return ``ax``.

    ``size`` encodes marker size (see :func:`_resolve_size`).

    Colour is one of three encodings. ``color`` is one colour for every point.
    ``hue`` + ``colors`` (a dict) colours by group, one legend entry per group:
    the groups are drawn in the order they first appear in the rows, or in
    ``hue_order`` (then every listed value
    gets its entry, also when it has no rows here, and unlisted values are not
    drawn); a group that ``colors`` lacks takes ``missing_color``. ``color_col``
    colours each point by a value through ``cmap`` and ``norm``; pass the same
    ``norm`` to every call that shares a colour bar, and build the bar from
    ``ScalarMappable(norm, cmap)``.

    ``jitter`` adds uniform noise to the positions: a half-width in data units
    for x, or an ``(x, y)`` pair; ``seed`` fixes it. ``rasterized`` rasterizes
    the marks (tens of thousands of points in a vector file).

    The painter draws the dots and nothing else. A reference line
    (:func:`annotations.reference_lines`), a shaded rectangle
    (:func:`annotations.shaded_region`), an interval per row
    (:func:`annotations.interval_bars`) and a text beside chosen points
    (:func:`annotations.point_labels`) are separate calls on the same Axes.
    """
    if color_col is not None and hue is not None:
        msg = "color_col (a value through cmap and norm) and hue (a colour per group): give one"
        raise ValueError(msg)
    if jitter is not None:
        df = _jittered(df, x, y, jitter, seed)

    marks = {
        "alpha": alpha,
        "edgecolors": edgecolors,
        "linewidths": linewidths,
        "marker": marker,
        "zorder": zorder,
        "rasterized": rasterized,
    }
    if hue is not None and colors:
        groups = [(key, df[df[hue] == key]) for key in level_order(df[hue], hue_order)]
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

    if xlabel is not None:
        ax.set_xlabel(xlabel)
    if ylabel is not None:
        ax.set_ylabel(ylabel)
    return ax


def plot_scatter(df, *, ax=None, figsize=(8, 6), title=None, ref_lines=None, shade=None, **opts):
    """A scatter figure of one panel; returns the Axes.

    Makes the Axes (unless ``ax`` is given) and, as the figure function, puts up
    to three painter calls on it: ``shaded_region(**shade)`` under the marks,
    ``scatter_panel`` with ``opts``, and the lines of ``ref_lines``. ``shade``
    is a dict of :func:`annotations.shaded_region` arguments (``x``, ``y``,
    ``color``, ``alpha``, ``text``, ``anchor``, ``text_style``). ``ref_lines`` is
    ``{"h": [...], "v": [...]}``: dashed grey lines at those y and x values, the
    vertical ones at half opacity, as this function has always drawn them; any
    other reference line or style is the caller's own ``reference_lines`` call.
    ``title`` titles the Axes.
    """
    if ax is None:
        _, ax = plt.subplots(figsize=figsize)
    if shade is not None:
        shaded_region(ax, **shade)
    scatter_panel(ax, df, **opts)
    if ref_lines:
        unknown = set(ref_lines) - {"h", "v"}
        if unknown:
            msg = (
                f"ref_lines takes 'h' and 'v'; got {sorted(unknown)}. Any other reference line "
                "is a call of annotations.reference_lines on the same Axes"
            )
            raise ValueError(msg)
        reference_lines(ax, h=ref_lines.get("h", ()))
        reference_lines(ax, v=ref_lines.get("v", ()), alpha=0.5)
    if title is not None:
        ax.set_title(title)
    return ax
