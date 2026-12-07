"""Several painter calls on one Axes, as one painter.

A grid cell holds one painter call. ``layers_panel`` is the painter to give it
when a panel is drawn by more than one call: dots over their intervals, a second
series, reference lines, a legend inside the axes. The panel stays configuration
(a list of painter calls) and needs no function of its own.
"""

from __future__ import annotations

__all__ = ["layers_panel"]


def layers_panel(ax, df, *, layers):
    """Draw ``layers`` onto ``ax`` in order and return ``ax``.

    Each layer is ``(painter, kwargs)`` or ``(painter, kwargs, data)``. A layer
    without ``data`` is painted with ``df`` (in a facet, the facet's rows).
    ``data`` is a frame, or a function of ``df`` that returns one (a summary of
    the facet's rows, say).
    """
    for layer in layers:
        if len(layer) == 2:
            painter, kwargs = layer
            data = df
        elif len(layer) == 3:
            painter, kwargs, data = layer
            if callable(data):
                data = data(df)
        else:
            msg = f"a layer is (painter, kwargs) or (painter, kwargs, data); got {len(layer)} items"
            raise ValueError(msg)
        painter(ax, data, **kwargs)
    return ax
