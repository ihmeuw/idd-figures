"""Several painter calls on one Axes, as one painter.

A panel is often drawn by more than one call: dots over their intervals, a second
series, reference lines, a legend inside the axes. In a grid the standard form is
the cell's own list (``cell(at, [paint(...), paint(...)])``), which shows each
painter on its own line. ``layers_panel`` is the same thing as one painter, for a
place that takes exactly one: a caller's own Axes, or a painter argument of a
function that is not a grid.

Math before it can draw: none of its own; each layer's is that layer's painter's.
Data contract: the rows each layer's painter takes. Axes precondition: those of
the layers' painters. It sets nothing on the Axes.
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
