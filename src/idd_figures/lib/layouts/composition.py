"""Ternary composition layout (mpltern engine).

Owns the Figure for the standalone composition scatter; the DRAWING lives in
:mod:`idd_figures.lib.painters.composition` (the painter takes the ternary Axes).
Split out of ``painters/`` per the painter/layout contract (.claude/DECISIONS.md
2026-08-02): painters never own a Figure. Geometry is explicit — the ternary
axes and the colorbar axes sit at declared figure fractions; no ``shrink``/
``pad`` space-stealing ("no automatic anything").
"""

from __future__ import annotations

import matplotlib.pyplot as plt

from idd_figures.lib.helpers.composition import ternary_xy
from idd_figures.lib.layouts.grids import axes_call
from idd_figures.lib.painters.annotations import point_labels
from idd_figures.lib.painters.composition import composition_panel

__all__ = ["corner_labels", "plot_composition"]

# explicit figure-fraction boxes: (left, bottom, width, height)
_TERNARY_BOX = (0.05, 0.05, 0.72, 0.88)
_CBAR_BOX = (0.86, 0.22, 0.03, 0.56)


def corner_labels(top, left, right):
    """The names of a ternary Axes' three corners, as a cell's ``axes=`` items.

    ``cell(..., projection="ternary", axes=corner_labels("health", "education",
    "income"))`` names the corners before the cell's painters run; the three are
    in the order of the painters' ``components`` (top, left, right).
    """
    return [
        axes_call("set_tlabel", top),
        axes_call("set_llabel", left),
        axes_call("set_rlabel", right),
    ]


def plot_composition(
    df,
    *,
    components,
    color_col,
    color_label=None,
    figsize=(9, 8),
    ternary_lim=None,
    gridlines=True,
    labels=None,
    text=None,
    text_where=None,
    text_style=None,
    **opts,
):
    """Standalone layout: create the ternary Axes, draw, add a colorbar; return fig.

    Requires the optional ``mpltern`` dependency (imported here so the rest of
    the library never needs it). Axes boxes are explicit figure fractions.

    ``ternary_lim`` is ``(tmin, tmax, lmin, lmax, rmin, rmax)`` for
    ``tax.set_ternary_lim``: widen it past 0 and 1 to bring rows with a negative
    share into view (None keeps the unit triangle, which clips them).
    ``gridlines`` draws the Axes' thin grid (the painter sets none). ``labels``
    names the three corners (top, left, right); None names them by their
    columns, with ``_index`` dropped and underscores as spaces. ``text`` names
    a column written beside the points, for the rows where the boolean column
    ``text_where`` is true when that is given (``text_style``: the keyword
    arguments of :func:`idd_figures.lib.painters.annotations.point_labels`);
    this function holds the Axes, so it asks it for the points' place
    (:func:`idd_figures.lib.helpers.composition.ternary_xy`) and calls
    ``point_labels``. ``opts`` are ``composition_panel``'s.
    """
    import mpltern  # noqa: F401  -- lazy/optional: registers the "ternary" projection

    fig = plt.figure(figsize=figsize)
    tax = fig.add_axes(_TERNARY_BOX, projection="ternary")
    if ternary_lim is not None:
        tax.set_ternary_lim(*ternary_lim)  # type: ignore[attr-defined]  # mpltern's Axes
    names = labels or [name.replace("_index", "").replace("_", " ") for name in components]
    tax.set_tlabel(names[0])  # type: ignore[attr-defined]
    tax.set_llabel(names[1])  # type: ignore[attr-defined]
    tax.set_rlabel(names[2])  # type: ignore[attr-defined]
    composition_panel(tax, df, components=components, color_col=color_col, **opts)
    if text is not None:
        placed = ternary_xy(tax, df, components=components, x="plane_x", y="plane_y")
        point_labels(
            tax, placed, x="plane_x", y="plane_y", text=text, where=text_where, **(text_style or {})
        )
    # grid(visible=False, linewidth=...) turns the grid ON (matplotlib enables it whenever
    # line properties are passed), so the style goes only with visible=True.
    if gridlines:
        tax.grid(visible=True, linewidth=0.4)
    else:
        tax.grid(visible=False)
    if tax.collections:
        cax = fig.add_axes(_CBAR_BOX)
        fig.colorbar(tax.collections[0], cax=cax, label=color_label or color_col)
    return fig
