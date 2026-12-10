"""Discrete bin legend painter — GENERAL, not map-specific.

A binned colour ramp rendered as its OWN panel: rectangle swatches with their
labels. Any figure that bins values (maps, heatmaps, choropleths) can drop this
into a reserved layout cell. No geo dependency. The continuous form of the same
legend, a colour bar in the swatches' rectangle, is the layout's
(:func:`idd_figures.lib.layouts.grids.bin_legend_cell` with
``use_colorbar=True``, or a ``colorbar(mappable, inset=...)`` cell): a colour
bar needs an Axes of its own, which a painter does not make.

Math before it can draw: the bins' colours and labels
(:func:`idd_figures.lib.colors.binned_colormap`,
:func:`idd_figures.lib.bins.map_bin_labels`), and where each swatch and label
goes inside the Axes (:func:`idd_figures.lib.helpers.legend.bin_swatches`). All
recommended in the caller. Data contract: one row per bin with its rectangle,
colour and label. Axes precondition: an Axes of its own with the frame and the
ticks off (the cell's ``axes=[axes_call("axis", "off")]``, which
``bin_legend_cell`` attaches). The swatches and labels are placed in fractions
of the Axes, so no limits are needed and the painter sets none.
"""

from __future__ import annotations

import pandas as pd
from matplotlib.patches import Rectangle

__all__ = ["bin_legend_panel"]


def bin_legend_panel(ax, df, *, edgecolor="black", edge_lw=0.5, fontsize=10):
    """Draw the swatches of a discrete bin legend onto ``ax``; return ``ax``.

    ``df`` has one row per bin, as
    :func:`idd_figures.lib.helpers.legend.bin_swatches` returns them: the
    swatch's rectangle (``left``, ``bottom``, ``width``, ``height``, in
    fractions of the Axes), its ``color``, and its ``label`` with the place of
    the label's top centre (``label_x``, ``label_y``); a row without a label
    gets no text. ``edgecolor`` and ``edge_lw`` outline the swatches;
    ``fontsize`` is the labels'.

    The painter does not turn the Axes' frame and ticks off: the cell does
    (``axes=[axes_call("axis", "off")]``).
    """
    for row in df.itertuples(index=False):
        ax.add_patch(
            Rectangle(
                (row.left, row.bottom),
                row.width,
                row.height,
                facecolor=row.color,
                edgecolor=edgecolor,
                linewidth=edge_lw,
                transform=ax.transAxes,
            )
        )
        if not (row.label is None or (pd.api.types.is_scalar(row.label) and pd.isna(row.label))):
            ax.text(
                row.label_x,
                row.label_y,
                row.label,
                ha="center",
                va="top",
                fontsize=fontsize,
                transform=ax.transAxes,
            )
    return ax
