"""Tick helpers: the values a cell is given to name the positions on an axis."""

from __future__ import annotations

__all__ = ["category_ticks"]


def category_ticks(names, *, reverse=False, **text):
    """The ticks that name categories drawn at 0, 1, 2, ...

    Does: pairs each category's position with its name. The helpers that place a
    mark per category (``bar_positions``, ``range_bar_positions``,
    ``heatmap_cells``, ``beeswarm_positions``) put category ``k`` at position
    ``k``, and no painter names anything on the axis.

    Takes: ``names``, the categories in the order they are drawn. ``reverse``
    names them from the last position down (a heatmap's rows: the first row is
    drawn on top, at the highest y). ``text`` is any other ``Axes.set_xticks``
    argument, such as ``rotation=45`` or ``fontsize=7``.

    Returns: a dict of ``Axes.set_xticks`` arguments, ``{"ticks": [0, 1, ...],
    "labels": [...]}`` plus ``text``, for a cell's ``xticks=`` or ``yticks=``.

    Recommended in: the caller.
    """
    labels = [str(name) for name in names]
    if reverse:
        labels.reverse()
    return {"ticks": list(range(len(labels))), "labels": labels, **text}
