"""Beeswarm helpers: the limits a beeswarm is placed in, and where its dots go.

A beeswarm has no painter of its own. Its dots are a scatter, drawn by
:func:`idd_figures.lib.painters.scatter.scatter_panel` from the positions and
the dot size that :func:`beeswarm_positions` computes::

    limits = beeswarm_limits(rows, category="group", value="value")
    cell(
        (0, 0),
        paint(
            scatter_panel,
            on_axes(beeswarm_positions, rows, category="group", value="value"),
            hue="kind",
            colors=palette,
            **BEESWARM_DOTS,
        ),
        xticks=category_ticks(level_order(rows["group"])),
        **limits,
    )

The placement works in pixels (``idd_figures.idd_beeswarm.find_optimal_s``), so
the limits, the box of the Axes and the size of the Figure are final before it
runs: it is math on the Axes, which is why it is run by the layout's cell
(``on_axes``) after the cell has set the caller's limits. Changing any of them
afterwards (a shared axis that widens the view, a figure resized after the
fact) leaves the dots at the wrong size and spacing.

How wide the swarms are is the caller's ``margin``: the placement takes the
largest dots at which no dot is farther than ``margin`` from its category's
line, and :func:`beeswarm_limits` puts the ends of the category axis ``margin +
edge_pad`` beyond the outer lines. One swarm therefore fills ``margin / (margin
+ edge_pad)`` of the way from its line to the edge of the panel: half with the
defaults, more with a larger ``margin``.

The dots' outline is part of their size. ``beeswarm_positions(linewidth=)`` is
the width the dots are drawn with: the placement allows for it, and the rows it
returns carry it (``swarm_linewidth``), which is where ``BEESWARM_DOTS`` tells
``scatter_panel`` to read it. An outline of another colour is the painter's
``edgecolors`` (``**{**BEESWARM_DOTS, "edgecolors": "black"}``).
"""

from __future__ import annotations

import numpy as np

from idd_figures.idd_beeswarm import SCATTER_LW, find_optimal_s
from idd_figures.lib.frames import level_order

__all__ = ["BEESWARM_DOTS", "beeswarm_limits", "beeswarm_margins", "beeswarm_positions"]

# What ``scatter_panel`` is told so that it draws the dots as the placement sized
# them: the columns ``beeswarm_positions`` adds, the outline's width among them.
BEESWARM_DOTS = {
    "x": "swarm_x",
    "y": "swarm_y",
    "size": "swarm_size",
    "linewidths": "swarm_linewidth",
    "edgecolors": None,
    "zorder": 1,
}


def _category_slots(df, category, order):
    """The category names in axis order and each row's slot (0, 1, 2, ...) among them.
    Without a ``category`` every row is in slot 0: one swarm, which has no name."""
    if category is None:
        if order is not None:
            msg = "category_order names the categories of a category column; category is None"
            raise ValueError(msg)
        return [], np.zeros(len(df), dtype=int)
    names = level_order(df[category], order)
    slot_of = {name: k for k, name in enumerate(names)}
    unknown = sorted({str(name) for name in df[category].unique() if name not in slot_of})
    if unknown:
        msg = f"categories that are not in category_order: {unknown}"
        raise ValueError(msg)
    return names, df[category].map(slot_of).to_numpy()


def beeswarm_limits(
    df,
    *,
    value,
    category=None,
    category_order=None,
    orient="v",
    one_sided=False,
    value_lim=None,
    value_stretch=0.2,
    margin=0.5,
    edge_pad=0.5,
):
    """The limits of the two axes a beeswarm of ``df`` is placed in.

    Does: gives the value axis the data's range with room on each side, and the
    category axis room for the dots beside the outer categories.

    Takes: ``df``, one row per dot, with its ``category`` and its ``value``
    (``category=None``: the rows are one swarm, at position 0). The
    value axis is ``value_lim``, or the data's range widened by ``value_stretch``
    of it on each side when None. The category axis runs ``margin + edge_pad``
    beyond the outer categories (0.15 on the unused side when ``one_sided``).
    ``orient`` says which axis is which (``"v"``: categories along x).
    ``category_order``, ``orient``, ``one_sided`` and ``margin`` are also
    :func:`beeswarm_positions`'s, and the two calls are given the same ones.

    Returns: ``{"xlim": (low, high), "ylim": (low, high)}``, the names a cell
    takes (``cell(..., **limits)``) and ``Axes.set`` too.

    Recommended in: the caller.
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


def beeswarm_positions(
    ax,
    df,
    *,
    value,
    category=None,
    category_order=None,
    orient="v",
    one_sided=False,
    gap_fraction=0.1,
    margin=0.5,
    marker="o",
    linewidth=SCATTER_LW,
    **engine,
):
    """Where each dot of a beeswarm goes on ``ax``, and the one size of the dots.

    Does: places the dots so that none overlap, at the largest size at which
    every dot stays within ``margin`` of its category's line (``gap_fraction``
    is the gap between dots as a share of a dot). The dots are measured in
    pixels against the limits and the size ``ax`` has when this runs.

    Takes: ``ax``, with the limits of both axes set (limits that are still
    automatic raise; :func:`beeswarm_limits` gives the usual ones), and ``df``,
    one row per dot. Category ``k`` of ``category_order`` (the categories' first
    appearance in the rows when None; a row whose category is not listed raises)
    is at position ``k``; with ``category=None`` the rows are one swarm, at
    position 0. ``orient`` is ``"v"`` (categories along x) or ``"h"``;
    ``one_sided`` keeps the dots on one side of the line. ``marker`` is the
    marker the dots are drawn with, since its outline is what is packed, and
    ``linewidth`` the width in points of the stroke they are drawn with (2 by
    default; 0 for none): a dot takes the room of its fill and its stroke.
    ``engine`` passes to ``idd_beeswarm.find_optimal_s`` verbatim: ``method``,
    ``process_order``, ``bin_order``, ``phi``, ``gravity``, ``shape_mode``,
    ``backend``, ``s_min``, ``s_max``, ``tol``, ``N_seq``, ``tol_seq``,
    ``max_iterations`` and the ``verbose_*`` switches (see ``idd_beeswarm``).

    Returns: the rows of ``df``, in their order, with ``swarm_x`` and
    ``swarm_y`` (the dot's position in data coordinates), ``swarm_size``
    (points squared, the same on every row), ``swarm_move`` (how far the dot
    sits from the row's value along the value axis, in the value's units and
    never negative: 0 on every row unless the engine was given a ``phi``, which
    lets it move a dot along that axis) and ``swarm_linewidth`` (``linewidth``,
    on every row). ``scatter_panel`` draws them with ``**BEESWARM_DOTS`` and the
    same ``marker``.

    Recommended in: the layout's cell, ``on_axes(beeswarm_positions, rows, ...)``.
    """
    if ax.get_autoscalex_on() or ax.get_autoscaley_on():
        msg = (
            "beeswarm_positions places the dots against the axes' limits, and these are still "
            "automatic: give the cell both, e.g. "
            "cell(..., **beeswarm_limits(df, category=..., value=...))"
        )
        raise ValueError(msg)
    if linewidth < 0:
        msg = f"linewidth is the stroke's width in points, 0 or more; got {linewidth}"
        raise ValueError(msg)
    _names, slots = _category_slots(df, category, category_order)
    values = df[value].to_numpy()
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
        linewidth=linewidth,
        **engine,
    )
    if placed is None:
        msg = "no dot size between s_min and s_max fits the margin (widen margin or lower s_min)"
        raise ValueError(msg)
    # the engine returns the points in the rows' order: align by position, not by index
    along_value = placed["ynew" if orient == "v" else "xnew"].to_numpy()
    return df.assign(
        swarm_x=placed["xnew"].to_numpy(),
        swarm_y=placed["ynew"].to_numpy(),
        swarm_size=float(size),
        swarm_move=np.abs(along_value - values),
        swarm_linewidth=float(linewidth),
    )


def beeswarm_margins(df, *, category=None, category_order=None, margin=0.5, one_sided=False):
    """The positions of the lines a beeswarm's dots are fitted to.

    Does: lists each category's own line and the line(s) ``margin`` away from it
    that its dots stay within.

    Takes: ``df`` and its ``category`` column (None: one swarm, at position 0), with
    the ``category_order``, ``margin`` and ``one_sided`` given to
    :func:`beeswarm_positions`.

    Returns: ``{"centres": [...], "margins": [...]}``, positions on the category
    axis, for two calls of :func:`idd_figures.lib.painters.annotations.reference_lines`
    (``v=`` when the categories are along x, ``h=`` otherwise).

    Recommended in: the caller.
    """
    _names, slots = _category_slots(df, category, category_order)
    centres = sorted({float(slot) for slot in slots})
    sides = (margin,) if one_sided else (-margin, margin)
    return {
        "centres": centres,
        "margins": [centre + side for centre in centres for side in sides],
    }
