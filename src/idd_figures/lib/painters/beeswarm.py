"""Beeswarm painter: the beeswarm layout engine under the painter contract.

``idd_figures.idd_beeswarm.find_optimal_s`` sizes and places the dots; this
module draws them on a given Axes. ``idd_figures.idd_beeswarm.idd_beeswarm``
(the figure-owning entry point) calls this painter, so there is one drawing
implementation. The engine is imported when the painter is called.

The engine works in pixels, so the limits, the axes' box and the figure's size
must be final before the dots are placed. The painter sets no limits: its
caller sets them before calling it (``ax.set(**beeswarm_limits(df, ...))`` for
the limits a beeswarm is usually given) and the painter reads them, raising when
they are still automatic. Changing any of them afterwards (a shared axis that
widens the view, a figure resized after the fact) leaves the dots at the wrong
size and spacing.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = ["beeswarm_limits", "beeswarm_panel"]


def _category_slots(df, category, order):
    """The category names in axis order and each row's slot (0, 1, 2, ...) among them."""
    names = list(df[category].unique()) if order is None else list(order)
    slot_of = {name: k for k, name in enumerate(names)}
    unknown = sorted({str(name) for name in df[category].unique() if name not in slot_of})
    if unknown:
        msg = f"categories that are not in category_order: {unknown}"
        raise ValueError(msg)
    return names, df[category].map(slot_of).to_numpy()


def beeswarm_limits(
    df,
    *,
    category,
    value,
    category_order=None,
    orient="v",
    one_sided=False,
    value_lim=None,
    value_stretch=0.2,
    margin=0.5,
    edge_pad=0.5,
):
    """The axes limits a beeswarm of ``df`` is placed in: ``{"xlim": ..., "ylim": ...}``.

    ``beeswarm_panel`` measures its dots in pixels against the limits of the Axes
    it is given, so its caller sets them first: ``ax.set(**beeswarm_limits(df,
    ...))``. The value axis is ``value_lim``, or the data's range widened by
    ``value_stretch`` of it on each side when None. The category axis runs
    ``margin + edge_pad`` beyond the outer categories (0.15 on the unused side
    when ``one_sided``). ``orient`` says which axis is which, as in the painter;
    ``category_order``, ``one_sided`` and ``margin`` are the painter's too, and
    the two calls are given the same ones.
    """
    values = df[value].to_numpy()
    _names, slots = _category_slots(df, category, category_order)
    if value_lim is None:
        spread = values.max() - values.min()
        value_lim = (values.min() - value_stretch * spread, values.max() + value_stretch * spread)
    low_pad = 0.15 if one_sided else margin + edge_pad  # the unused side stays slim
    category_lim = (slots.min() - low_pad, slots.max() + margin + edge_pad)
    if orient == "v":
        return {"xlim": category_lim, "ylim": value_lim}
    return {"xlim": value_lim, "ylim": category_lim}


def _margin_lines(ax, slots, *, margin, orient, one_sided):
    """The lines the dots are fitted to: each category's line and its margin(s)."""
    line = ax.axvline if orient == "v" else ax.axhline
    for slot in sorted(set(slots)):
        if not one_sided:
            line(slot - margin, color="gray", linestyle=":", linewidth=2)
        line(slot + margin, color="gray", linestyle=":", linewidth=2)
        line(slot, color="gray", linestyle="-", linewidth=0.5, alpha=0.3)


def _colour_groups(df, hue, colors, color):
    """``(legend label, row mask, face colour)`` per hue value, in order of first appearance."""
    if hue is None:
        return [(None, np.ones(len(df), dtype=bool), color)]
    colors = colors or {}
    present = list(pd.unique(df[hue].dropna()))
    missing = sorted({str(level) for level in present if level not in colors})
    if missing:
        msg = f"no colour for the hue values {missing}"
        raise ValueError(msg)
    levels = df[hue].to_numpy()
    return [(str(level), levels == level, colors[level]) for level in present]


def beeswarm_panel(
    ax,
    df,
    *,
    category,
    value,
    hue=None,
    colors=None,
    color="C0",
    category_order=None,
    orient="v",
    one_sided=False,
    gap_fraction=0.1,
    margin=0.5,
    marker="o",
    alpha=None,
    draw_margin=False,
    xlabel=None,
    ylabel=None,
    **engine,
):
    """Draw a beeswarm of ``value`` per ``category`` onto ``ax`` and return ``ax``.

    The dots are placed so that none overlap, at the largest size at which every
    dot stays within ``margin`` of its category's line (``gap_fraction`` is the
    gap between dots as a share of a dot). ``orient`` is ``"v"`` (categories
    along x) or ``"h"``; ``one_sided`` keeps the dots on one side of the line.
    The categories follow ``category_order`` (their first appearance in the rows
    when None); a row whose category is not in ``category_order`` raises.

    ``hue`` colours the dots by ``colors[hue value]`` (one legend entry per
    value, in order of first appearance; rows with a missing hue are not drawn);
    without it every dot takes ``color``.

    The dots are placed against the limits ``ax`` has when the painter is
    called, so both axes' limits must be set before it: by the caller, with
    :func:`beeswarm_limits` for the usual ones. An Axes whose limits are still
    automatic raises. The painter names the category ticks and sets no limit.
    ``draw_margin`` draws the margin lines the dots are fitted to.

    ``engine`` passes to ``idd_beeswarm.find_optimal_s`` verbatim: ``method``,
    ``process_order``, ``bin_order``, ``phi``, ``gravity``, ``shape_mode``,
    ``backend``, ``s_min``, ``s_max``, ``tol``, ``N_seq``, ``tol_seq``,
    ``max_iterations`` and the ``verbose_*`` switches (see ``idd_beeswarm``).
    """
    from idd_figures.idd_beeswarm import SCATTER_LW, find_optimal_s

    if ax.get_autoscalex_on() or ax.get_autoscaley_on():
        msg = (
            "beeswarm_panel places its dots against the axes' limits, and these are still "
            "automatic: set both before calling it, e.g. "
            "ax.set(**beeswarm_limits(df, category=..., value=...))"
        )
        raise ValueError(msg)
    values = df[value].to_numpy()
    names, slots = _category_slots(df, category, category_order)
    size, placed, _extent, _history = find_optimal_s(
        slots,
        values,
        gap_fraction,
        margin,
        ax.get_figure(),
        ax,
        orient=orient,
        one_sided=one_sided,
        marker=marker,
        **engine,
    )
    if placed is None:
        msg = "no dot size between s_min and s_max fits the margin (widen margin or lower s_min)"
        raise ValueError(msg)
    if draw_margin:
        _margin_lines(ax, slots, margin=margin, orient=orient, one_sided=one_sided)

    # the engine returns the points in the rows' order: align by position, not by index
    x_new, y_new = placed["xnew"].to_numpy(), placed["ynew"].to_numpy()
    for label, mask, face in _colour_groups(df, hue, colors, color):
        ax.scatter(
            x_new[mask],
            y_new[mask],
            s=size,
            marker=marker,
            facecolors=face,
            edgecolors=None,
            linewidths=SCATTER_LW,
            alpha=alpha,
            label=label,
        )

    ticks = list(range(len(names)))
    if orient == "v":
        ax.set_xticks(ticks)
        ax.set_xticklabels(names)
    else:
        ax.set_yticks(ticks)
        ax.set_yticklabels(names)
    if xlabel is not None:
        ax.set_xlabel(xlabel)
    if ylabel is not None:
        ax.set_ylabel(ylabel)
    return ax
