"""General scatter painter: size and colour encodings of a dot per row.

Absorbs the AROC scatter, the "left behind" quadrant scatter, and the background
scatter of the AID figures — they differ only in encodings (all parameters).

A dot per row is also the mark of four charts that need no painter of their own,
each a few painter calls on one Axes (a cell's list of ``paint`` calls):
a dot with an interval per row (:func:`annotations.interval_bars`, then the
dots), a dumbbell (``interval_bars`` between the two ends, then a call per end),
a jittered strip (the rows moved by :func:`idd_figures.lib.helpers.scatter.jitter`;
a second call with ``marker="_"`` and ``edgecolors=None`` marks each strip's
centre) and a beeswarm (the rows placed by
:func:`idd_figures.lib.helpers.beeswarm.beeswarm_positions`). A text beside
chosen points is :func:`annotations.point_labels`, a reference line
:func:`annotations.reference_lines` and a shaded rectangle
:func:`annotations.shaded_region`; ``plot_scatter``, the standalone figure
function, makes those calls for its ``ref_lines`` and ``shade`` arguments.

Math before it can draw: none for a plain scatter. A size that is a function of
a column, positions moved by noise and a beeswarm's positions are computed
before the painter is called; helpers: :func:`idd_figures.lib.style.size_by_logpop`
(or any function of the column) and ``jitter``, recommended in the caller, and
``beeswarm_positions``, recommended in the layout's cell.

Data contract: one row per dot, with its position in two columns; optionally a
column of sizes (points squared), a column of groups or a column of values to
colour by. Axes precondition: none. On a categorical axis the positions are the
categories' codes (:func:`idd_figures.lib.colors.category_codes`) and the tick
names are the cell's ``xticks`` (:func:`idd_figures.lib.helpers.ticks.category_ticks`).
"""

from __future__ import annotations

import matplotlib.pyplot as plt

from idd_figures.lib.frames import level_order
from idd_figures.lib.painters.annotations import reference_lines, shaded_region

__all__ = ["plot_scatter", "scatter_panel"]


def _resolve_size(size, df):
    """``size`` as a scalar or a value per point: None, a number, or a column's values
    (one number when the column holds one value)."""
    if size is None:
        return None
    if isinstance(size, (int, float)):
        return size
    if isinstance(size, str):
        sizes = df[size].to_numpy()
        # One size for every dot is passed as one number: matplotlib then draws the
        # dots as one marker stamped at each position, as it does for a scalar size
        # (a beeswarm's dots, whose size column holds one value).
        if len(sizes) and (sizes == sizes[0]).all():
            return sizes[0]
        return sizes
    msg = (
        "size must be None, a number or a column name; a size computed from a column is "
        "computed before the painter is called: df.assign(dot=fn(df[column])), size='dot'"
    )
    raise TypeError(msg)


def _resolve_linewidths(linewidths, df):
    """``linewidths`` as given, or, when it names a column, that column's values (one
    number when the column holds one value, as for a size)."""
    if isinstance(linewidths, str):
        return _resolve_size(linewidths, df)
    return linewidths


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
    hue_order=None,
    missing_color=None,
    color_col=None,
    cmap="viridis",
    norm=None,
    rasterized=False,
):
    """Draw a scatter onto ``ax`` and return ``ax``.

    ``size`` is the marker size in points squared: a number, or the name of a
    column that holds each dot's (``s_default`` when None). ``linewidths`` is the
    width of the dots' stroke in points: what ``Axes.scatter`` takes, or the name of
    a column that holds it (a beeswarm's rows carry the width they were placed for:
    ``helpers.beeswarm.BEESWARM_DOTS``).

    Colour is one of three encodings. ``color`` is one colour for every point.
    ``hue`` + ``colors`` (a dict) colours by group, one legend entry per group:
    the groups are drawn in the order they first appear in the rows, or in
    ``hue_order`` (then every listed value
    gets its entry, also when it has no rows here, and unlisted values are not
    drawn); a group that ``colors`` lacks takes ``missing_color``. ``color_col``
    colours each point by a value through ``cmap`` and ``norm``; pass the same
    ``norm`` to every call that shares a colour bar, and build the bar from
    ``ScalarMappable(norm, cmap)``.

    ``rasterized`` rasterizes the marks (tens of thousands of points in a vector
    file).

    The painter draws the dots and sets nothing on the Axes. A reference line
    (:func:`annotations.reference_lines`), a shaded rectangle
    (:func:`annotations.shaded_region`), an interval per row
    (:func:`annotations.interval_bars`) and a text beside chosen points
    (:func:`annotations.point_labels`) are separate calls on the same Axes.
    """
    if color_col is not None and hue is not None:
        msg = "color_col (a value through cmap and norm) and hue (a colour per group): give one"
        raise ValueError(msg)
    marks = {
        "alpha": alpha,
        "edgecolors": edgecolors,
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
                linewidths=_resolve_linewidths(linewidths, g),
                **marks,
            )
    else:
        s = _resolve_size(size, df)
        encoding = (
            {"color": color}
            if color_col is None
            else {"c": df[color_col], "cmap": cmap, "norm": norm}
        )
        ax.scatter(
            df[x],
            df[y],
            s=s_default if s is None else s,
            label=label,
            linewidths=_resolve_linewidths(linewidths, df),
            **encoding,
            **marks,
        )
    return ax


def plot_scatter(
    df,
    *,
    ax=None,
    figsize=(8, 6),
    title=None,
    xlabel=None,
    ylabel=None,
    ref_lines=None,
    shade=None,
    **opts,
):
    """A scatter figure of one panel; returns the Axes.

    Makes the Axes (unless ``ax`` is given), labels its axes with ``xlabel`` and
    ``ylabel`` and, as the figure function, puts up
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
    if xlabel is not None:
        ax.set_xlabel(xlabel)
    if ylabel is not None:
        ax.set_ylabel(ylabel)
    if title is not None:
        ax.set_title(title)
    return ax
