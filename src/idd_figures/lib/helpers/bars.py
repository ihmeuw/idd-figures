"""Bar helpers: where each bar of a chart goes, and how wide it is."""

from __future__ import annotations

import numpy as np
import pandas as pd

from idd_figures.lib.frames import level_order

__all__ = ["bar_positions", "range_bar_positions", "range_dot_positions"]

_ARRANGEMENTS = ("stacked", "grouped")


def _before(parts):
    """For each column of ``parts``, the sum of the columns to its left (zero for the first)."""
    before = np.zeros_like(parts)
    before[:, 1:] = np.cumsum(parts, axis=1)[:, :-1]
    return before


def _place(rows, *, x, value, hue, x_order, hue_order, grouped, width, offset, base):
    """One panel's bars: which rows are drawn, their position, start and width, and the
    series and slot each belongs to (as indices, for the drawing order)."""
    slots = list(dict.fromkeys(rows[x])) if x_order is None else list(x_order)
    keys = [None] if hue is None else level_order(rows[hue], hue_order)
    slot_at = pd.Index(slots).get_indexer(rows[x])
    series_at = (
        np.zeros(len(rows), dtype=int) if hue is None else pd.Index(keys).get_indexer(rows[hue])
    )
    drawn = (slot_at >= 0) & (series_at >= 0)
    slot_at, series_at = slot_at[drawn], series_at[drawn]
    taken = np.zeros((len(slots), len(keys)), dtype=int)
    np.add.at(taken, (slot_at, series_at), 1)
    if (taken > 1).any():
        slot, series = np.argwhere(taken > 1)[0]
        which = "" if hue is None else f" of {keys[series]!r}"
        msg = (
            f"more than one row{which} for {slots[slot]!r}; a bar chart has one bar per "
            f"{x!r} and hue value (for the panels of a facet, name their columns in by=)"
        )
        raise ValueError(msg)
    values = rows[value].to_numpy(dtype="float64")[drawn]
    start = np.zeros(len(values)) if base is None else rows[base].to_numpy(dtype="float64")[drawn]
    centres = slot_at.astype("float64") + offset
    if grouped:
        each = width / len(keys) if keys else width
        position = centres + (series_at - (len(keys) - 1) / 2) * each
    else:
        each = width
        position = centres
        filled = np.zeros((len(slots), len(keys)))
        filled[slot_at, series_at] = np.nan_to_num(values)
        up = _before(np.clip(filled, 0, None))
        down = _before(np.clip(filled, None, 0))
        start = start + np.where(values >= 0, up[slot_at, series_at], down[slot_at, series_at])
    return drawn, position, start, np.full(len(values), each), series_at, slot_at


def bar_positions(
    df,
    *,
    x,
    value,
    hue=None,
    x_order=None,
    hue_order=None,
    arrangement="stacked",
    width=0.8,
    offset=0.0,
    base=None,
    interval=None,
    by=None,
):
    """The bars of a bar chart: each row with its bar's position, start and width.

    Does: gives each category a slot at 0, 1, 2, ... and places every row's bar
    in its category's slot. ``arrangement="stacked"`` piles a slot's bars in the
    series' order, positive values up from the base and negative values down;
    ``"grouped"`` sets them side by side.

    Takes: ``df``, tidy: ``x`` names the bar's category, ``value`` its length and
    ``hue`` (optional) its series; a category and series pair has at most one
    row. The categories take their slots in ``x_order`` and the series stack (or
    stand side by side) in ``hue_order``; either is the order of first
    appearance when None, and a row of a category or series that is not listed
    is left out. A slot's bars fill ``width`` of the slot and are shifted by
    ``offset``, so two calls with half the width and opposite offsets put two
    stacks in each slot. ``base`` names a column holding where each bar starts
    (zero when None); a waterfall is ``base`` = the running sum of the values
    before each row. ``interval`` is a ``(lo, hi)`` pair of columns holding the
    two ends of an interval measured, like the value, from where the bar
    starts. ``by`` names one or more columns whose groups are placed separately
    (the panels of a facet), each with its own slots when ``x_order`` is None.

    Returns: the rows that are drawn, with ``position`` (the bar's centre on the
    category axis), ``start`` (where it begins on the value axis) and ``width``;
    with ``interval`` also ``interval_lo`` and ``interval_hi``, the interval's
    two ends on the value axis. The rows are in drawing order: series by series,
    each in the order of its slots (group by group with ``by``). A missing value
    counts as zero in a stack and keeps its row. This is what
    :func:`idd_figures.lib.painters.bars.bars_panel` draws; the names of the
    slots are :func:`idd_figures.lib.helpers.ticks.category_ticks`.

    Recommended in: the caller.
    """
    if arrangement not in _ARRANGEMENTS:
        msg = f"arrangement must be one of {_ARRANGEMENTS}, got {arrangement!r}"
        raise ValueError(msg)
    options = {
        "x": x,
        "value": value,
        "hue": hue,
        "x_order": x_order,
        "hue_order": hue_order,
        "grouped": arrangement == "grouped",
        "width": width,
        "offset": offset,
        "base": base,
    }
    count = len(df)
    drawn = np.zeros(count, dtype=bool)
    position, start, each = (np.full(count, np.nan) for _ in range(3))
    panel, series, slot = (np.zeros(count, dtype=int) for _ in range(3))
    if by is None:
        panels = [np.arange(count)]
    else:
        keys = [by] if isinstance(by, str) else list(by)
        panels = list(df.groupby(keys, sort=False).indices.values())
    for number, at in enumerate(panels):
        kept, placed_at, begins, widths, series_at, slot_at = _place(df.iloc[at], **options)
        at = np.asarray(at)[kept]  # noqa: PLW2901 -- the panel's rows, narrowed to the drawn ones
        drawn[at] = True
        position[at], start[at], each[at] = placed_at, begins, widths
        panel[at], series[at], slot[at] = number, series_at, slot_at
    in_order = np.lexsort((slot[drawn], series[drawn], panel[drawn]))  # stable; last key first
    bars = (
        df[drawn]
        .assign(position=position[drawn], start=start[drawn], width=each[drawn])
        .iloc[in_order]
    )
    if interval is not None:
        lo, hi = interval
        bars = bars.assign(
            interval_lo=bars[lo].to_numpy(dtype="float64") + bars["start"].to_numpy(),
            interval_hi=bars[hi].to_numpy(dtype="float64") + bars["start"].to_numpy(),
        )
    return bars


def _pair_values(years):
    """``years`` as a list: the two values of a pair, or the one value of a chart with
    one bar per group (given alone, or as a list of one)."""
    values = list(years) if isinstance(years, (list, tuple)) else [years]
    if len(values) not in (1, 2):
        msg = f"years is one value or a pair of them, got {years!r}"
        raise ValueError(msg)
    return values


def range_bar_positions(
    df,
    *,
    group_col,
    years,
    pair_col="year_id",
    group_order=None,
    bar_width=0.38,
    pair_offset=None,
):
    """The rows of a range-bar chart with the position of the bar each belongs to.

    Does: gives the groups the positions 0, 1, 2, ... and puts a group's two
    bars to either side of its position: the bar of the first of ``years`` to
    the left, the bar of the second to the right. With one value for ``years``
    a group has one bar, on its position.

    Takes: ``df`` with a group in ``group_col`` and one of the two ``years`` in
    ``pair_col`` (the column that tells a group's two bars apart; years by
    default, any two-level column otherwise): the statistics, one row per group
    and pair value, or the unit values, many rows per bar. ``years`` is a pair
    ``(first, second)``, or one value (``2023``, or ``(2023,)``) for a chart
    with one bar per group, which ``pair_offset`` does not move. ``group_order`` is
    the groups' order (their first appearance in ``df`` when None; frames
    placed for one chart are given the same order). ``pair_offset`` is each
    bar's distance from its group's position (None: ``bar_width / 2 + 0.02``).
    ``bar_width`` is also the length of the tick that marks a bar's mean.

    Returns: the rows whose group is in the order and whose pair value is one of
    ``years``, with ``position`` and with ``tick_left`` and ``tick_right``, the
    two ends of the mean's tick (half of ``bar_width`` to either side of the
    position), in drawing order: group by group, the first of ``years`` before
    the second, otherwise as they were. A group of the order
    without rows keeps its position, empty. This is what
    :func:`idd_figures.lib.painters.bars.range_bars_panel` draws; the groups'
    names are :func:`idd_figures.lib.helpers.ticks.category_ticks`.

    Recommended in: the caller.
    """
    pair = _pair_values(years)
    order = level_order(df[group_col], group_order)
    group_at = pd.Index(order).get_indexer(df[group_col])
    pair_at = pd.Index(pair).get_indexer(df[pair_col])
    drawn = (group_at >= 0) & (pair_at >= 0)
    group_at, pair_at = group_at[drawn], pair_at[drawn]
    off = bar_width / 2 + 0.02 if pair_offset is None else pair_offset
    if len(pair) == 1:
        position = group_at.astype("float64")  # one bar per group, on the group's position
    else:
        position = np.where(pair_at == 0, group_at - off, group_at + off)
    in_order = np.lexsort((pair_at, group_at))  # stable: by group, then by pair value
    placed = df[drawn].assign(
        position=position,
        tick_left=position - bar_width / 2,
        tick_right=position + bar_width / 2,
    )
    return placed.iloc[in_order]


def range_dot_positions(
    df,
    *,
    group_col,
    years,
    pair_col="year_id",
    group_order=None,
    bar_width=0.38,
    pair_offset=None,
    spread=0.7,
    seed=0,
):
    """The unit values of a range-bar chart with each dot's position beside its bar.

    Does: puts every unit value at its bar's position
    (:func:`range_bar_positions`) plus seeded uniform noise, so that the dots of
    one bar do not lie on each other.

    Takes: ``df``, one row per unit value, with the columns and the options of
    :func:`range_bar_positions` (the same ``group_order``, ``bar_width`` and
    ``pair_offset`` as the statistics were placed with). ``spread`` is the width
    of the noise as a share of ``bar_width``; ``seed`` fixes the draw.

    Returns: the rows :func:`range_bar_positions` returns, in that order, with
    the noise added to ``position`` (and without the tick's two ends, which
    belong to a bar). This is the ``values_df`` of
    :func:`idd_figures.lib.painters.bars.range_bars_panel`.

    Recommended in: the caller.
    """
    dots = range_bar_positions(
        df,
        group_col=group_col,
        years=years,
        pair_col=pair_col,
        group_order=group_order,
        bar_width=bar_width,
        pair_offset=pair_offset,
    )
    dots = dots.drop(columns=["tick_left", "tick_right"])
    rng = np.random.default_rng(seed)
    noise = (rng.random(len(dots)) - 0.5) * bar_width * spread
    return dots.assign(position=dots["position"].to_numpy() + noise)
