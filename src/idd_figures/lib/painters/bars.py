"""Ranked within-group range bars comparing two snapshots (dispersion).

Each group gets a start-year and end-year bar: line = min->max, short tick =
mean, diamond = median, optional faint jittered dots = the detailed units.
Groups are ordered by end-year median. Indicator-generic: column names and the
colour-by key are parameters.

Data contract: ``stats_df`` is long with columns ``[group_col, pair_col, "lo",
"hi", "med", "mean"]`` (``pair_col`` is ``"year_id"`` unless given) and
(optionally) the ``name_col`` and ``color_by`` columns. ``values_df`` (optional)
holds the detailed unit values with a ``value_col`` for the jittered dots.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

__all__ = ["plot_range_bars", "range_bars_panel"]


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
    tick_rotation=90,
    tick_fontsize=8,
):
    """Draw ranked range bars onto ``ax`` and return ``ax``.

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
    column), turned by ``tick_rotation`` at ``tick_fontsize``. ``ylabel`` labels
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
    wide = wide.sort_values(f"med_{y1}")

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
    ax.set_xticklabels(labels, rotation=tick_rotation, fontsize=tick_fontsize)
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
