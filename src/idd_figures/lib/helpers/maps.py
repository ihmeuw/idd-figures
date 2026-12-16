"""Map helper: geometries cut to a map's extent.

This module imports shapely, so importing it means "I want maps", as
:mod:`idd_figures.lib.painters.maps` does; the rest of the helpers never pull it.
"""

from __future__ import annotations

from shapely.geometry import box

__all__ = ["clip_to_extent"]


def clip_to_extent(gdf, extent):
    """The geometries of ``gdf`` cut to a map's extent.

    Does: keeps the part of every geometry that lies inside the extent's box
    (``GeoDataFrame.clip``).

    Takes: ``gdf``, a GeoDataFrame in longitude and latitude. ``extent`` is the
    map's ``[lon_min, lon_max, lat_min, lat_max]``.

    Returns: a GeoDataFrame of the cut geometries; rows that lie outside are
    gone, and it is empty when nothing lies inside. A layer of lines that
    covers the globe (the disputed boundaries) is cut with this before
    :func:`idd_figures.lib.painters.maps.outline_painter` draws it, which draws
    every line it is given. A layer of polygons is not cut for that painter: a
    polygon cut by the box gets the box's edge as part of its outline.

    Recommended in: the caller. ``map_cell``, ``map_panel`` and ``map_facet``
    (:mod:`idd_figures.lib.layouts.maps`) run it on their ``disputed_gdf``.
    """
    return gdf.clip(box(extent[0], extent[2], extent[1], extent[3]))
