"""Legend helper: where the swatches of a bin legend go inside their Axes."""

from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = ["bin_swatches"]


def bin_swatches(
    colors,
    labels=None,
    *,
    spacing=0.01,
    margin=0.05,
    bin_bottom=0.45,
    bin_top=0.85,
    label_gap=0.08,
):
    """The swatches of a bin legend: one row per bin with its rectangle and its label.

    Does: lays the bins' swatches out as one centred row of equal rectangles
    across the legend's Axes, and puts each label under its swatch.

    Takes: ``colors``, one color per bin in order, and ``labels``, one text per
    bin (None: no labels). The rest are fractions of the Axes: ``margin`` is
    left free at each side, ``spacing`` between two swatches; the swatches
    reach from ``bin_bottom`` to ``bin_top``; a label's top is ``label_gap``
    under its swatch.

    Returns: a frame with one row per bin: ``left``, ``bottom``, ``width`` and
    ``height`` (the rectangle), ``color``, ``label``, and ``label_x``,
    ``label_y`` (where the label is centred and where its top is). This is what
    :func:`idd_figures.lib.painters.legend.bin_legend_panel` draws.

    Recommended in: the caller.
    """
    count = len(colors)
    if labels is not None and len(labels) != count:
        msg = f"bin_swatches: {count} colors and {len(labels)} labels; a bin has one of each"
        raise ValueError(msg)
    width = (1 - 2 * margin - (count - 1) * spacing) / count if count else 0.0
    lefts = margin + np.arange(count) * (width + spacing)
    if count:
        lefts = lefts + (0.5 - (lefts + width / 2).mean())  # centre the row of swatches
    tones = np.empty(count, dtype="object")
    texts = np.full(count, None, dtype="object")
    for k in range(count):
        tones[k] = colors[k]  # a color may be a tuple or an array: kept whole
        if labels is not None:
            texts[k] = labels[k]
    return pd.DataFrame(
        {
            "left": lefts,
            "bottom": np.full(count, float(bin_bottom)),
            "width": np.full(count, float(width)),
            "height": np.full(count, float(bin_top - bin_bottom)),
            "color": tones,
            "label": texts,
            "label_x": lefts + width / 2,
            "label_y": np.full(count, float(bin_bottom - label_gap)),
        }
    )
