"""Bar painters: bars from a base (``bars_panel``) and paired range bars.

``bars_panel`` draws one bar per row: at the row's position on the category
axis, from its start over its value, as wide as its width. Stacked bars, bars
side by side and a waterfall are the same marks at other positions and starts,
so they have no painter of their own.

``range_bars_panel`` draws within-group range bars comparing two snapshots
(dispersion). Each group has a start-year and an end-year bar: line = min->max,
short tick = mean, diamond = median, optional faint dots = the detailed units.
Indicator-generic: column names and the colour-by key are parameters.

Math before they can draw: where each bar goes. For ``bars_panel`` the slot of
each category, the stack's running sums or the side-by-side places within a
slot, and an interval's two ends on the value axis:
:func:`idd_figures.lib.helpers.bars.bar_positions`. For ``range_bars_panel``
each bar's place beside its group's position, and for the unit dots that place
plus seeded noise: :func:`idd_figures.lib.helpers.bars.range_bar_positions` and
:func:`idd_figures.lib.helpers.bars.range_dot_positions`. The statistics of a
range bar (lo, hi, med, mean) are the caller's. All three helpers are
recommended in the caller.

Data contract: for ``bars_panel`` one row per bar with its position, start,
value and width (optionally its series and the two ends of an interval); for
``range_bars_panel`` one row per group and pair value with ``lo``, ``hi``,
``med``, ``mean``, the bar's position and the two ends of its mean tick, and
optionally a second frame of unit values with each dot's position. Axes precondition: none. Both painters set
nothing on the Axes: the names at the positions are the cell's ``xticks`` /
``yticks`` (:func:`idd_figures.lib.helpers.ticks.category_ticks`), as are the
axis labels, the limits and the scale.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

from idd_figures.lib.frames import level_order
from idd_figures.lib.painters.annotations import interval_bars
from idd_figures.lib.style import per_series

__all__ = ["bars_panel", "plot_range_bars", "range_bars_panel"]


def _hue_series(df, hue, hue_order):
    """``[(key, rows)]`` of the series in drawing order (one keyless series without ``hue``)."""
    if hue is None:
        return [(None, df)]
    return [(key, df[df[hue] == key]) for key in level_order(df[hue], hue_order)]


def _unstick_floating(bars, starts, *, horizontal):
    """Keep the axis limit pinned to a bar's start only where that start is zero.

    matplotlib pins the limit to every bar's start, so a bar that begins at the
    data's extreme (a waterfall step down from the top) would sit on the frame
    with no margin.
    """
    for patch, begins in zip(bars, starts, strict=True):
        if begins != 0:
            sticky = patch.sticky_edges.x if horizontal else patch.sticky_edges.y
            sticky.clear()  # type: ignore[union-attr]  # a list at run time


def bars_panel(
    ax,
    df,
    *,
    value,
    position="position",
    start="start",
    width="width",
    hue=None,
    hue_order=None,
    colors=None,
    labels=None,
    horizontal=False,
    interval=None,
    err_style=None,
    edgecolor=None,
    linewidth=None,
    alpha=None,
    zorder=None,
    value_fmt=None,
    value_style=None,
):
    """Draw one bar per row of ``df`` onto ``ax`` and return ``ax``.

    ``df`` has one row per bar, as
    :func:`idd_figures.lib.helpers.bars.bar_positions` returns them: the bar is
    centred at its ``position`` on the category axis, begins at its ``start`` on
    the value axis (``start=None``: at zero), runs over its ``value`` and is
    ``width`` thick (a column, or one number for every bar). ``horizontal`` runs
    the bars along x with the positions on y (``axes_call("invert_yaxis")`` is
    the cell's). The painter names no tick: the names at the positions are the
    cell's ``xticks=category_ticks(categories)`` (``yticks=`` when
    ``horizontal``).

    ``hue`` names the bar's series. The series are drawn in ``hue_order`` (their
    first appearance in the rows when None; a value not listed is not drawn), as
    in :func:`lines.lines_panel`; ``colors`` and ``labels`` are one value or a
    dict keyed by hue value.

    ``interval`` is a ``(lo, hi)`` pair of columns holding the two ENDS of an
    interval on the value axis (``("interval_lo", "interval_hi")`` from
    ``bar_positions``), drawn at the bar's position with
    :func:`annotations.interval_bars`; ``err_style`` is that function's keyword
    arguments (``cap_s`` among them). The intervals are drawn after every bar and,
    with a ``zorder``, at that level unless ``err_style`` gives its own.
    ``value_fmt`` writes each bar's value at
    its end with ``Axes.bar_label`` (a ``%`` or ``{}`` format); ``value_style``
    is ``bar_label``'s keyword arguments over font size 7 and a 1-point padding.
    A row with a missing value or start draws no bar.

    A line at zero, a legend and an axis scale are separate calls on the same
    Axes (:func:`annotations.reference_lines`, :func:`annotations.axes_legend`).
    """
    labels = labels if labels is not None else {}
    level = {} if zorder is None else {"zorder": zorder}
    intervals = {"color": "0.2", "linewidth": 0.7, **level, **(err_style or {})}
    span = "xerr" if horizontal else "yerr"
    with_interval = []
    draw, start_name = (ax.barh, "left") if horizontal else (ax.bar, "bottom")
    for key, rows in _hue_series(df, hue, hue_order):
        values = rows[value].to_numpy(dtype="float64")
        begins = np.zeros(len(rows)) if start is None else rows[start].to_numpy(dtype="float64")
        keep = np.isfinite(values) & np.isfinite(begins)
        thick = rows[width].to_numpy(dtype="float64")[keep] if isinstance(width, str) else width
        bars = draw(
            rows[position].to_numpy(dtype="float64")[keep],
            values[keep],
            thick,
            color=per_series(colors, key),
            edgecolor=edgecolor,
            linewidth=linewidth,
            alpha=alpha,
            label=labels.get(key, key) if isinstance(labels, dict) else labels,
            **{start_name: begins[keep]},
            **level,
        )
        _unstick_floating(bars, begins[keep], horizontal=horizontal)
        if interval is not None:
            ends = rows.dropna(subset=list(interval))
            if len(ends):  # a series with no interval at all adds no empty layer
                with_interval.append(ends)
        if value_fmt is not None:
            ax.bar_label(
                bars, fmt=value_fmt, **{"fontsize": 7, "padding": 1, **(value_style or {})}
            )
    for ends in with_interval:  # after every bar: over them at the same z-order
        interval_bars(ax, ends, x=position, y=position, **{span: tuple(interval)}, **intervals)
    return ax


def _draw_bar(
    ax,
    xpos,
    lo,
    hi,
    mean,
    tick_left,
    tick_right,
    *,
    edgecolor,
    lw=7,
    mean_lw=2.0,
    zorder=2,
    mean_zorder=3,
):
    ax.plot([xpos, xpos], [lo, hi], color=edgecolor, solid_capstyle="round", lw=lw, zorder=zorder)
    ax.hlines(mean, tick_left, tick_right, color=edgecolor, lw=mean_lw, zorder=mean_zorder)


_NO_BAR = object()  # the pair value of a bar that a chart with one bar per group lacks


def range_bars_panel(
    ax,
    stats_df,
    *,
    years,
    position="position",
    mean_tick=("tick_left", "tick_right"),
    pair_col="year_id",
    group_col=None,
    color_by=None,
    colors=None,
    values_df=None,
    value_col="value",
    grey="#BDBDBD",
    med_dark="#222222",
    med_light="#C8C8C8",
    bar_lw=7,
    mean_lw=2.0,
    med_s=28,
    dot_s=3,
    dot_alpha=0.15,
    diamond_col="med",
    dot_color=None,
    zorder=2,
    mean_zorder=3,
    diamond_zorder=4,
    dot_zorder=1,
):
    """Draw a pair of range bars per group, or one, onto ``ax`` and return ``ax``.

    ``stats_df`` has one row per bar, as
    :func:`idd_figures.lib.helpers.bars.range_bar_positions` returns them: the
    bar's ``position`` on the x-axis, its ``lo``, ``hi`` and ``mean``,
    the two ends of the tick that marks its mean (the ``mean_tick`` pair of
    columns), and in ``pair_col`` which of the two ``years`` it is (``(start, end)``; the
    column that tells a group's two bars apart, years by default, any two-level
    column otherwise). The bar of the first is grey; the bar of the second takes
    ``colors[row's color_by value]`` (``color_by`` names a column, so the groups
    of one region share a colour). A row of another pair value is not drawn.
    With one value for ``years`` (``2023``, or ``(2023,)``) a group has one bar,
    drawn as the second of a pair is.

    A diamond marks the value in ``diamond_col`` on each bar: the median
    (``"med"``) by default, any other column of ``stats_df`` by its name, and no
    diamond with None (the frame then needs no such column).

    ``values_df`` (optional) holds the detailed units, one row per dot, as
    :func:`idd_figures.lib.helpers.bars.range_dot_positions` returns them: the
    dot's ``position`` and its value in ``value_col``. A dot takes the colour of
    its bar, or ``dot_color`` when one is given; it is matched to its bar by
    ``group_col`` and ``pair_col`` (``group_col`` is needed only for that).

    ``bar_lw`` and ``mean_lw`` are
    the line widths of the range and of the mean tick in points, ``med_s`` the
    diamond's size, ``dot_s`` / ``dot_alpha`` the unit dots' size and
    opacity.

    The unit dots sit at ``dot_zorder``, the range at ``zorder``, the mean's tick
    at ``mean_zorder`` and the diamond at ``diamond_zorder`` (1, 2, 3 and 4: each
    over the one before). Dots over their bar are ``dot_zorder=2.5``, or 5 to put
    them over the diamond too; a bar raised with ``zorder`` needs its tick and
    its diamond raised with it.

    The painter draws the values and positions as given and sets nothing on the
    Axes. A caller who wants the bars relative to the group's mean divides
    ``lo``, ``hi``, ``med``, ``mean`` and the unit values by it, declares the log
    scale on the cell (``yscale={"value": "log", "base": 2}``) and adds the line
    at 1 with ``reference_lines``; a caller who wants the y-axis from 0, the
    names turned upright or the x-axis trimmed to the groups gives that to the
    cell (``exemplar_range_bars_two_panel`` does all of it).
    """
    colors = colors or {}
    pair = tuple(years) if isinstance(years, (list, tuple)) else (years,)
    if len(pair) not in (1, 2):
        msg = f"range_bars_panel: years is one value or a pair of them, got {years!r}"
        raise ValueError(msg)
    first, second = pair if len(pair) == 2 else (_NO_BAR, pair[0])
    dots = {}
    if values_df is not None:
        if group_col is None:
            msg = "range_bars_panel: values_df needs group_col, which matches a dot to its bar"
            raise ValueError(msg)
        dots = dict(tuple(values_df.groupby([group_col, pair_col], sort=False)))
    pairs = stats_df[pair_col].to_numpy()
    absent = [None for _ in range(len(stats_df))]
    groups = stats_df[group_col].tolist() if dots else absent
    tones = stats_df[color_by].tolist() if color_by else absent
    marked = absent if diamond_col is None else stats_df[diamond_col].tolist()
    drawn = stats_df[[position, "lo", "hi", "mean", *mean_tick]].to_numpy(dtype="float64")
    for k, (at, lo, hi, mean, tick_left, tick_right) in enumerate(drawn):
        if pairs[k] == first:
            edge, med_color = grey, med_light
        elif pairs[k] == second:
            edge = colors.get(tones[k], grey) if color_by else "C0"
            med_color = med_dark
        else:
            continue
        units = dots.get((groups[k], pairs[k])) if dots else None
        if units is not None:
            ax.scatter(
                units[position],
                units[value_col],
                s=dot_s,
                color=edge if dot_color is None else dot_color,
                alpha=dot_alpha,
                edgecolors="none",
                zorder=dot_zorder,
            )
        _draw_bar(
            ax,
            at,
            lo,
            hi,
            mean,
            tick_left,
            tick_right,
            edgecolor=edge,
            lw=bar_lw,
            mean_lw=mean_lw,
            zorder=zorder,
            mean_zorder=mean_zorder,
        )
        if diamond_col is not None:
            ax.scatter(at, marked[k], marker="D", s=med_s, color=med_color, zorder=diamond_zorder)
    return ax


def plot_range_bars(
    stats_df,
    *,
    group_col,
    years,
    ax=None,
    figsize=(10, 6),
    name_col="group_name",
    ylabel=None,
    group_order=None,
    pair_col="year_id",
    bar_width=0.38,
    pair_offset=None,
    values_df=None,
    seed=0,
    **opts,
):
    """A range-bar figure of one panel; returns the Axes.

    ``years`` is a pair of values of ``pair_col`` (two bars per group) or one
    value (one bar per group).
    As the figure function (a caller) it does what the painter does not: it
    places the bars (:func:`idd_figures.lib.helpers.bars.range_bar_positions`;
    the groups in ``group_order``, their first appearance in ``stats_df`` when
    None) and the unit dots of ``values_df``
    (:func:`idd_figures.lib.helpers.bars.range_dot_positions`, with ``seed``),
    makes the Axes (unless ``ax`` is given), calls ``range_bars_panel`` with
    ``opts``, names the groups' ticks by their ``name_col`` values (the group
    ids when the frame lacks that column) and labels the y-axis with ``ylabel``.
    """
    from idd_figures.lib.helpers.bars import range_bar_positions, range_dot_positions
    from idd_figures.lib.helpers.ticks import category_ticks

    order = level_order(stats_df[group_col], group_order)
    place = {
        "group_col": group_col,
        "years": years,
        "pair_col": pair_col,
        "group_order": order,
        "bar_width": bar_width,
        "pair_offset": pair_offset,
    }
    dots = None if values_df is None else range_dot_positions(values_df, seed=seed, **place)
    if ax is None:
        _, ax = plt.subplots(figsize=figsize)
    range_bars_panel(
        ax,
        range_bar_positions(stats_df, **place),
        years=years,
        pair_col=pair_col,
        group_col=group_col,
        values_df=dots,
        **opts,
    )
    if name_col in stats_df.columns:
        named = stats_df.drop_duplicates(group_col).set_index(group_col)[name_col]
        names = [named[group] for group in order]
    else:
        names = order
    ax.set_xticks(**category_ticks(names))
    if ylabel is not None:
        ax.set_ylabel(ylabel)
    return ax
