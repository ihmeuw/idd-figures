"""Histogram painter: one sample as binned counts.

One sample per call; samples are overlaid by calling again on the same Axes
(the layers of a :func:`layers.layers_panel` cell). The painter bins and draws
and computes no other statistic: a median line or a note on the values the bin
edges leave out is the caller's number, drawn with
:func:`annotations.reference_lines` / :func:`annotations.corner_text`.
"""

from __future__ import annotations

import numpy as np

__all__ = ["histogram_panel"]


def histogram_panel(
    ax,
    df,
    *,
    value,
    weights=None,
    bins=30,
    density=False,
    color="C0",
    alpha=None,
    fill=True,
    outline=None,
    outline_lw=1.2,
    label=None,
    zorder=1,
    x_margin=None,
    xlabel=None,
    ylabel=None,
):
    """Draw the histogram of ``df[value]`` onto ``ax`` and return ``ax``.

    ``weights`` names a column that weights every row; a row whose value or
    weight is missing or not finite is left out. ``bins`` is a number of bins
    over the sample's own range, or the bin edges (values outside the edges are
    not counted; samples that share an axis need the same edges). ``density``
    scales the counts to unit area.

    ``fill`` draws the filled shape in ``color`` at ``alpha``; ``outline`` (a
    colour) adds the step outline of the same counts one z-order level above,
    ``outline_lw`` points wide. With ``fill=False`` only the outline is drawn,
    in ``outline`` or else ``color``. The shape stands on zero, which the axis
    keeps as its limit. ``x_margin`` sets the x margin (0 puts the outer bin
    edges on the sides of the axes); None leaves it alone. ``label`` is the
    sample's legend entry. An empty sample draws nothing.
    """
    rows = df[[value] if weights is None else [value, weights]]
    rows = rows[np.isfinite(rows.to_numpy(dtype="float64")).all(axis=1)]
    if len(rows):
        counts, edges = np.histogram(
            rows[value].to_numpy(dtype="float64"),
            bins=bins,
            weights=None if weights is None else rows[weights].to_numpy(dtype="float64"),
            density=density,
        )
        if fill:
            ax.stairs(
                counts, edges, fill=True, color=color, alpha=alpha, zorder=zorder, label=label
            )
        if outline is not None or not fill:
            ax.stairs(
                counts,
                edges,
                fill=False,
                color=color if outline is None else outline,
                linewidth=outline_lw,
                alpha=None if fill else alpha,
                zorder=zorder + 1,
                label=None if fill else label,
            )
    if x_margin is not None:
        ax.margins(x=x_margin)
    if xlabel is not None:
        ax.set_xlabel(xlabel)
    if ylabel is not None:
        ax.set_ylabel(ylabel)
    return ax
