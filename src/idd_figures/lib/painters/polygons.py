"""Polygon painter: closed shapes given by their vertices, flat or coloured by a value.

The mark of a hexbin (the bins that
:func:`idd_figures.lib.helpers.hexbin.hexbin_bins` counts) and of any other
shape a caller has as vertices in the Axes' data coordinates. Shapes of a map
are :mod:`idd_figures.lib.painters.maps`.

Math before it can draw: none of its own. For a hexbin, the binning; helper:
``hexbin_bins``, recommended in the caller.

Data contract: one row per vertex, the vertices of a polygon in order around it
and sharing the value of the ``polygon`` column; a ``value`` column, when one is
named, holds one value per polygon (the value of its first row is used). Axes
precondition: the scale of each axis is the one the vertices were computed for
(a hexbin counted with ``xscale="log"`` is drawn on a log x axis).
"""

from __future__ import annotations

from matplotlib.collections import PolyCollection

__all__ = ["polygons_panel"]


def polygons_panel(
    ax,
    df,
    *,
    x,
    y,
    polygon,
    value=None,
    cmap="viridis",
    norm=None,
    color="C0",
    edgecolor="face",
    linewidths=0.0,
    alpha=None,
    zorder=1,
    label=None,
):
    """Draw the polygons of ``df`` onto ``ax`` and return ``ax``.

    ``polygon`` names the column that says which polygon a vertex belongs to;
    the polygons are drawn in the order they first appear. With ``value`` each
    polygon is coloured by its value through ``cmap`` and ``norm`` (None: linear
    over the values' range; ``LogNorm()`` for a log scale). The colour bar is
    ``ScalarMappable(norm, cmap)`` on the same ``norm`` object; a norm passed
    without limits takes the values' range here, when the polygons are painted,
    so the bar is built after. Without ``value`` every polygon is ``color``.
    ``edgecolor`` (``"face"``: the fill's own) and ``linewidths`` are the
    outline's; ``label`` is the collection's legend label. ``zorder`` is 1, the
    one matplotlib gives its own collections (``Axes.hexbin`` among them).

    The data limits of ``ax`` grow to hold the polygons, as with matplotlib's
    own plot methods; limits the cell has set stay as set.
    """
    if not len(df):
        return ax
    groups = df.groupby(polygon, sort=False)
    shapes = [rows[[x, y]].to_numpy(dtype="float64") for _, rows in groups]
    collection = PolyCollection(
        shapes,
        closed=True,
        edgecolors=edgecolor,
        linewidths=linewidths,
        alpha=alpha,
        zorder=zorder,
        label=label,
    )
    if value is None:
        collection.set_facecolor(color)
    else:
        collection.set_array(groups[value].first().to_numpy(dtype="float64"))
        collection.set_cmap(cmap)
        collection.set_norm(norm)
        collection.autoscale_None()
    ax.add_collection(collection)
    ax.autoscale_view()
    return ax
