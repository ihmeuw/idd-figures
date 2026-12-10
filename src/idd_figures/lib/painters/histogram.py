"""Histogram painter: the bins of one sample as a stepped shape.

One sample per call; samples are overlaid by calling again on the same Axes (a
cell's list of painter calls).

Math before it can draw: the binning. Helper:
:func:`idd_figures.lib.helpers.histogram.histogram_bins`, recommended in the
caller. The painter computes nothing: a median line or a note on the values the
bin edges leave out is the caller's number, drawn with
:func:`annotations.reference_lines` / :func:`annotations.corner_text`.

Data contract: one row per bin with its left edge, its right edge and its height,
the bins in order and adjoining. Axes precondition: none.
"""

from __future__ import annotations

import numpy as np

__all__ = ["histogram_panel"]


def histogram_panel(
    ax,
    df,
    *,
    left="left",
    right="right",
    height="height",
    color="C0",
    alpha=None,
    fill=True,
    outline=None,
    outline_lw=1.2,
    label=None,
    zorder=1,
    outline_zorder=2,
):
    """Draw the bins in ``df`` as a histogram onto ``ax`` and return ``ax``.

    ``df`` has one row per bin: ``left`` and ``right`` name the columns of its
    edges and ``height`` the column of its height, as
    :func:`idd_figures.lib.helpers.histogram.histogram_bins` returns them. The
    bins are in order and adjoin (each bin's left edge is the right edge of the
    one before); anything else raises. A frame without rows draws nothing.

    ``fill`` draws the filled shape in ``color`` at ``alpha`` and ``zorder``;
    ``outline`` (a colour) adds the step outline of the same bins at
    ``outline_zorder`` (2, one level over the default fill; a fill raised with
    ``zorder`` needs it raised too), ``outline_lw`` points wide. With ``fill=False`` only the outline is drawn,
    in ``outline`` or else ``color``. The shape stands on zero, which the axis
    keeps as its limit. ``label`` is the sample's legend entry.

    The painter sets nothing on the Axes: the scale, the limits, the x margin
    (``axes_call("margins", x=0)`` puts the outer bin edges on the sides) and the
    axis labels are the cell's values.
    """
    if not len(df):
        return ax
    lefts = df[left].to_numpy(dtype="float64")
    rights = df[right].to_numpy(dtype="float64")
    if not np.allclose(lefts[1:], rights[:-1]):
        msg = (
            "histogram_panel draws the bins of one sample, in order and adjoining; "
            f"{left!r} and {right!r} do not line up (several samples in one frame? "
            "draw each with its own call)"
        )
        raise ValueError(msg)
    heights = df[height].to_numpy(dtype="float64")
    edges = np.append(lefts, rights[-1])
    if fill:
        ax.stairs(heights, edges, fill=True, color=color, alpha=alpha, zorder=zorder, label=label)
    if outline is not None or not fill:
        ax.stairs(
            heights,
            edges,
            fill=False,
            color=color if outline is None else outline,
            linewidth=outline_lw,
            alpha=None if fill else alpha,
            zorder=outline_zorder,
            label=None if fill else label,
        )
    return ax
