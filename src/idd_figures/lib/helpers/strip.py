"""Strip helper: the rows of a ranked strip, each with its position and the span of its values."""

from __future__ import annotations

import numpy as np

__all__ = ["strip_positions"]


def strip_positions(df, *, values, by=None, ascending=True, start=0.0):
    """The rows of a ranked strip with each row's position and the two ends of its span.

    Does: puts the rows in the order of ``by`` and gives them the positions
    ``start``, ``start + 1``, ``start + 2``, ...; finds, for each row, the lowest
    and the highest of its ``values``.

    Takes: ``df``, one row per unit, with one column per value that is marked on
    the unit's row; ``values`` names those columns (a list, or one name). ``by``
    names the column (or columns) the units are ranked by, which need not be one
    of ``values`` (None: the rows keep their order). ``ascending`` is the
    direction of the ranking, as ``DataFrame.sort_values`` takes it: True gives
    the first position to the lowest. ``start`` is the first position. Rows set
    apart from the ranked ones (a total over them, a reference) are a second
    call, with a ``start`` past the last ranked position.

    Returns: the rows in the order of their positions, with ``position``,
    ``span_lo`` and ``span_hi``. Rows that tie in ``by`` keep their order. A
    value a row lacks is left out of its span, and a row with none of
    ``values`` has no span (NaN). A row without a value in ``by`` has no rank:
    it raises a ValueError. The span is what
    :func:`idd_figures.lib.painters.annotations.interval_bars` draws
    (``xerr=("span_lo", "span_hi")``, or ``yerr`` for an upright strip), and a
    mark per value is one call of
    :func:`idd_figures.lib.painters.scatter.scatter_panel` per column, at
    ``position``. The units' names are a cell's ``yticks`` (or ``xticks``):
    ``{"ticks": rows["position"], "labels": rows[<the names>]}``.

    Recommended in: the caller.
    """
    columns = list(values) if isinstance(values, (list, tuple)) else [values]
    if not columns:
        msg = "values names no column: a row's span needs at least one"
        raise ValueError(msg)
    ordered = df if by is None else _ranked(df, by, ascending)
    return ordered.assign(
        position=start + np.arange(len(ordered), dtype="float64"),
        span_lo=ordered[columns].min(axis=1),
        span_hi=ordered[columns].max(axis=1),
    )


def _ranked(df, by, ascending):
    """``df`` sorted by ``by`` (ties keep their order); a row without a value in ``by`` raises."""
    keys = list(by) if isinstance(by, (list, tuple)) else [by]
    unranked = int(df[keys].isna().any(axis=1).sum())
    if unranked:
        msg = (
            f"{unranked} row(s) have no value in {keys}: a missing value has no rank. "
            "Leave those rows out, or place them with a call of their own (start=)."
        )
        raise ValueError(msg)
    return df.sort_values(keys, ascending=ascending, kind="stable")
