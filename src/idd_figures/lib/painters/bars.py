"""Bar painters: bars from a base (``bars_panel``) and ranked range bars.

``bars_panel`` draws one bar per row of a tidy frame: a category on one axis, a
value on the other, an optional ``hue`` whose bars are stacked or set side by
side within each category's slot. A waterfall is the same painter with a
``base`` column (each bar starts where the one before ended), so it has no
painter of its own.

``range_bars_panel`` draws ranked within-group range bars comparing two
snapshots (dispersion). Each group gets a start-year and end-year bar: line =
min->max, short tick = mean, diamond = median, optional faint jittered dots =
the detailed units. Groups are ordered by end-year median. Indicator-generic:
column names and the colour-by key are parameters. Its data contract:
``stats_df`` is long with columns ``[group_col, pair_col, "lo", "hi", "med",
"mean"]`` (``pair_col`` is ``"year_id"`` unless given) and (optionally) the
``name_col`` and ``color_by`` columns. ``values_df`` (optional) holds the
detailed unit values with a ``value_col`` for the jittered dots.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

from idd_figures.lib.frames import level_order
from idd_figures.lib.painters.annotations import interval_bars
from idd_figures.lib.style import per_series

__all__ = ["bars_panel", "plot_range_bars", "range_bars_panel"]

_ARRANGEMENTS = ("stacked", "grouped")


def _slot_values(rows, *, x, column, slots, key):
    """``rows[column]`` laid out over ``slots``: NaN where a slot has no row."""
    repeated = rows.loc[rows[x].duplicated(), x]
    if len(repeated):
        which = "" if key is None else f" of {key!r}"
        msg = (
            f"more than one row{which} for {sorted(map(str, repeated.unique()))}; "
            "bars_panel draws one bar per x and hue value"
        )
        raise ValueError(msg)
    return rows.set_index(x)[column].reindex(slots).to_numpy(dtype="float64")


def _hue_series(df, hue, hue_order):
    """``[(key, rows)]`` of the series in drawing order (one keyless series without ``hue``)."""
    if hue is None:
        return [(None, df)]
    return [(key, df[df[hue] == key]) for key in level_order(df[hue], hue_order)]


def _interval_ends(rows, *, x, slots, lo, hi, start, positions):
    """Each bar's interval as absolute ends at the bar's position; bars without one dropped."""
    ends = rows.set_index(x)[[lo, hi]].reindex(slots).astype("float64")
    ends = ends.set_axis(["lo", "hi"], axis=1).add(start, axis=0)
    return ends.assign(at=positions).dropna()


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


def _category_ticks(ax, names, *, horizontal):
    """Name the category axis' slots 0, 1, 2, ...: the painter assigns them, so it names them."""
    text = [str(name) for name in names]
    if horizontal:
        ax.set_yticks(range(len(text)), text)
    else:
        ax.set_xticks(range(len(text)), text)


def bars_panel(
    ax,
    df,
    *,
    x,
    value,
    hue=None,
    x_order=None,
    hue_order=None,
    colors=None,
    labels=None,
    arrangement="stacked",
    horizontal=False,
    width=0.8,
    offset=0.0,
    base=None,
    lo=None,
    hi=None,
    err_style=None,
    edgecolor=None,
    linewidth=None,
    alpha=None,
    zorder=None,
    value_fmt=None,
    value_style=None,
    xlabel=None,
    ylabel=None,
):
    """Draw one bar per row of ``df`` onto ``ax`` and return ``ax``.

    ``df`` is tidy: ``x`` names the bar's category, ``value`` its length and
    ``hue`` (optional) its series. Each category has a slot at 0, 1, 2, ... in
    ``x_order`` (the order of first appearance when None; a category not listed
    is not drawn), named on the category axis (the tick labels' rotation and
    font are the caller's, set on the Axes). The series are drawn in
    ``hue_order`` (their first appearance in the rows when None;
    a value not listed is not drawn), as in :func:`lines.lines_panel`;
    ``colors`` and ``labels`` are one value or a dict keyed by hue value. A
    category and hue pair has at most one row.

    ``arrangement="stacked"`` piles a slot's bars: positive values stack up from
    the base and negative values stack down, in the series' order.
    ``"grouped"`` sets them side by side. Either way the slot's bars fill
    ``width`` of the slot and are shifted by ``offset``, so two calls with
    half the width and opposite offsets put two stacks in each slot.
    ``horizontal`` runs the bars along x with the categories down y (first
    category at the bottom; ``ax.invert_yaxis()`` is the caller's).

    ``base`` names a column holding where each bar starts (zero when None). A
    waterfall is ``base`` = the running sum of the values before each row, with
    ``hue`` = the sign: three lines of the caller's, no painter of its own.

    ``lo`` and ``hi`` name the two ENDS of an interval in the value's own units
    (measured, like the value, from where the bar starts), drawn at the bar's
    end with :func:`annotations.interval_bars`; ``err_style`` is that function's
    keyword arguments (``capsize`` among them). ``value_fmt`` writes each bar's
    value at its end with ``Axes.bar_label`` (a ``%`` or ``{}`` format);
    ``value_style`` is ``bar_label``'s keyword arguments over font size 7 and a
    1-point padding. A missing value draws no bar.

    A line at zero, a legend and an axis scale are separate calls on the same
    Axes (:func:`annotations.reference_lines`, :func:`annotations.axes_legend`).
    """
    if arrangement not in _ARRANGEMENTS:
        msg = f"arrangement must be one of {_ARRANGEMENTS}, got {arrangement!r}"
        raise ValueError(msg)
    slots = list(dict.fromkeys(df[x])) if x_order is None else list(x_order)
    series = _hue_series(df, hue, hue_order)
    labels = labels if labels is not None else {}
    grouped = arrangement == "grouped"
    each = width / len(series) if grouped and series else width
    centres = np.arange(len(slots), dtype="float64") + offset
    up, down = np.zeros(len(slots)), np.zeros(len(slots))
    level = {} if zorder is None else {"zorder": zorder}
    intervals = {"color": "0.2", "linewidth": 0.7}
    if zorder is not None:
        intervals["zorder"] = zorder + 0.5
    intervals.update(err_style or {})
    draw, start_name = (ax.barh, "left") if horizontal else (ax.bar, "bottom")
    for k, (key, rows) in enumerate(series):
        rows = rows[rows[x].isin(slots)]  # noqa: PLW2901 -- the series' rows, narrowed
        lay = {"x": x, "slots": slots, "key": key}
        values = _slot_values(rows, column=value, **lay)
        start = np.zeros(len(slots)) if base is None else _slot_values(rows, column=base, **lay)
        if grouped:
            positions = centres + (k - (len(series) - 1) / 2) * each
        else:
            positions = centres
            start = start + np.where(values >= 0, up, down)
            up = up + np.clip(np.nan_to_num(values), 0, None)
            down = down + np.clip(np.nan_to_num(values), None, 0)
        keep = np.isfinite(values) & np.isfinite(start)
        bars = draw(
            positions[keep],
            values[keep],
            each,
            color=per_series(colors, key),
            edgecolor=edgecolor,
            linewidth=linewidth,
            alpha=alpha,
            label=labels.get(key, key) if isinstance(labels, dict) else labels,
            **{start_name: start[keep]},
            **level,
        )
        _unstick_floating(bars, start[keep], horizontal=horizontal)
        if lo is not None and hi is not None:
            ends = _interval_ends(
                rows, x=x, slots=slots, lo=lo, hi=hi, start=start, positions=positions
            )
            span = {"xerr": ("lo", "hi")} if horizontal else {"yerr": ("lo", "hi")}
            interval_bars(ax, ends, x="at", y="at", **span, **intervals)
        if value_fmt is not None:
            ax.bar_label(
                bars, fmt=value_fmt, **{"fontsize": 7, "padding": 1, **(value_style or {})}
            )
    _category_ticks(ax, slots, horizontal=horizontal)
    if xlabel is not None:
        ax.set_xlabel(xlabel)
    if ylabel is not None:
        ax.set_ylabel(ylabel)
    return ax


def _draw_bar(
    ax,
    xpos,
    lo,
    hi,
    med,
    mean,
    *,
    edgecolor,
    med_color,
    transform=None,
    lw=7,
    bw=0.38,
    mean_lw=2.0,
    med_s=28,
):
    if transform:
        lo, hi, med, mean = lo / transform, hi / transform, med / transform, mean / transform
    ax.plot([xpos, xpos], [lo, hi], color=edgecolor, solid_capstyle="round", lw=lw, zorder=2)
    ax.hlines(mean, xpos - bw / 2, xpos + bw / 2, color=edgecolor, lw=mean_lw, zorder=3)
    ax.scatter(xpos, med, marker="D", s=med_s, color=med_color, zorder=4)


def _draw_dots(ax, xpos, values, color, *, rng, transform=None, bw=0.38, s=3, alpha=0.15):
    v = np.asarray(values, dtype="float64")
    if transform:
        v = v / transform
    jitter = (rng.random(len(v)) - 0.5) * bw * 0.7
    ax.scatter(
        np.full(len(v), xpos) + jitter,
        v,
        s=s,
        color=color,
        alpha=alpha,
        edgecolors="none",
        zorder=1,
    )


def range_bars_panel(
    ax,
    stats_df,
    *,
    group_col,
    years,
    group_order=None,
    color_by=None,
    colors=None,
    relative=False,
    values_df=None,
    value_col="value",
    grey="#BDBDBD",
    med_dark="#222222",
    med_light="#C8C8C8",
    bar_width=0.38,
    seed=0,
    pair_col="year_id",
    name_col="group_name",
    pair_offset=None,
    bar_lw=7,
    mean_lw=2.0,
    med_s=28,
    dot_s=3,
    dot_alpha=0.15,
    ylabel=None,
):
    """Draw a pair of range bars per group onto ``ax`` and return ``ax``.

    ``stats_df`` is long: one row per group and ``pair_col`` value with ``lo``,
    ``hi``, ``med`` and ``mean``. The groups run left to right in ``group_order``
    (their first appearance in the rows when None; a group not listed is not
    drawn). The painter ranks nothing: a caller who wants the groups by their
    median, or by region and then by size within a region, sorts ``stats_df``
    that way or passes the order. ``color_by`` names a column that is constant
    within a group; ``colors`` maps its values to the colour of the group's
    second bar, so the groups of one region share a colour.

    ``years`` is the ``(start, end)`` pair of values of ``pair_col`` (the column
    that tells a group's two bars apart; years by default, any two-level column
    otherwise). With ``relative=True`` everything is divided by that group-year's
    mean and the y-axis is log2 (vs the group mean).

    ``bar_width`` is the width of the mean tick and of the dots' jitter;
    ``pair_offset`` is each bar's distance from its group's tick (None:
    ``bar_width / 2 + 0.02``). ``bar_lw`` and ``mean_lw`` are the line widths of
    the range and of the mean tick in points, ``med_s`` the median diamond's
    size, ``dot_s`` / ``dot_alpha`` the unit dots' size and opacity. The tick
    labels are the ``name_col`` values (the group ids when the frame lacks that
    column), upright at 8 points as this painter has always drawn them. ``ylabel`` labels
    the y-axis (None: no label, or "relative to group mean" when ``relative``).
    """
    colors = colors or {}
    y0, y1 = years
    wide = stats_df.pivot(index=group_col, columns=pair_col, values=["lo", "hi", "med", "mean"])
    wide.columns = [f"{stat}_{yr}" for stat, yr in wide.columns]
    meta_cols = [c for c in (name_col, color_by) if c and c in stats_df.columns]
    if meta_cols:
        meta = stats_df.drop_duplicates(group_col).set_index(group_col)[meta_cols]
        wide = wide.join(meta)
    order = level_order(stats_df[group_col], group_order)
    unknown = [group for group in order if group not in wide.index]
    if unknown:
        msg = f"group_order names groups that stats_df has no rows for: {unknown}"
        raise ValueError(msg)
    wide = wide.reindex(order)

    x = np.arange(len(wide))
    off = bar_width / 2 + 0.02 if pair_offset is None else pair_offset
    rng = np.random.default_rng(seed)
    dot_lookup = {}
    if values_df is not None:
        dot_lookup = {
            k: g[value_col].to_numpy() for k, g in values_df.groupby([group_col, pair_col])
        }

    for i, (gid, row) in enumerate(wide.iterrows()):
        color = colors.get(row[color_by], grey) if color_by else "C0"
        # (pair value, x position, bar colour, median colour) of the group's two bars
        pair = ((y0, x[i] - off, grey, med_light), (y1, x[i] + off, color, med_dark))
        if values_df is not None:
            for year, xpos, edge, _ in pair:
                _draw_dots(
                    ax,
                    xpos,
                    dot_lookup.get((gid, year), []),
                    edge,
                    rng=rng,
                    transform=row[f"mean_{year}"] if relative else None,
                    bw=bar_width,
                    s=dot_s,
                    alpha=dot_alpha,
                )
        for year, xpos, edge, med_color in pair:
            _draw_bar(
                ax,
                xpos,
                row[f"lo_{year}"],
                row[f"hi_{year}"],
                row[f"med_{year}"],
                row[f"mean_{year}"],
                edgecolor=edge,
                med_color=med_color,
                transform=row[f"mean_{year}"] if relative else None,
                lw=bar_lw,
                bw=bar_width,
                mean_lw=mean_lw,
                med_s=med_s,
            )

    ax.set_xticks(x)
    labels = wide[name_col] if name_col in wide.columns else wide.index
    ax.set_xticklabels(labels, rotation=90, fontsize=8)
    ax.set_xlim(-0.7, len(wide) - 0.3)
    if relative:
        ax.set_yscale("log", base=2)
        ax.set_ylim(0.25, 4)
        ax.axhline(1, color="k", lw=0.8, ls="--")
        ax.set_ylabel("relative to group mean" if ylabel is None else ylabel)
    else:
        ax.set_ylim(0, None)
        if ylabel is not None:
            ax.set_ylabel(ylabel)
    return ax


def plot_range_bars(stats_df, *, ax=None, figsize=(10, 6), **opts):
    """Standalone one-painter layout for range bars; returns the Axes."""
    if ax is None:
        _, ax = plt.subplots(figsize=figsize)
    return range_bars_panel(ax, stats_df, **opts)
