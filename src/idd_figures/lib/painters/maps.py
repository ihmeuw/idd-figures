"""Map painters: draw on a cartopy GeoAxes the layout creates, and return it.

Requires the geo stack (cartopy, geopandas/shapely) — this module imports cartopy
at top, so importing it means "I want maps"; the rest of the library never pulls it.
Painters never own the Figure, never save, and never set the axes *position* (the
layout owns geometry). Data prep (loading, merging, masking, reprojection) is the
caller's job — these receive prepared GeoDataFrames / 2-D arrays.

Math before they can draw: the classes of a binned map (the bin a value falls
in, the colours and the labels of the bins), and the cut of a layer that covers
the globe (the disputed boundaries) to the map's extent. Helpers, recommended in
the caller: :func:`idd_figures.lib.bins.clip_to_bins`,
:func:`idd_figures.lib.bins.map_bin_labels`,
:func:`idd_figures.lib.colors.binned_colormap`,
:func:`idd_figures.lib.helpers.maps.clip_to_extent`. Axes precondition: a cartopy
GeoAxes whose extent and aspect are set. The painters set nothing on the Axes:
the extent, the aspect and an ``ocean="fill"`` background (the Axes' face
colour) are the cell's values, which
:func:`idd_figures.lib.layouts.maps.map_axes_calls` lists and
:func:`idd_figures.lib.layouts.maps.map_cell` asks for.

Draw order (matplotlib's ``zorder``; the higher is drawn over the lower). The
levels a map has unless the caller gives others: ocean 0; the grey backdrop and
the admin 1 outlines 1; the data (polygons or raster) 2; the boundary overlay
and the disputed lines 3; lakes 5. Each layer's level is an argument of its
painter, and in ``map_cell_painter`` the ``zorder`` key of the layer's style
dict: ``admin1_style={"zorder": 2.5}`` puts the admin 1 outlines over the data
and under the boundary.

Outlines: :func:`outline_painter` draws every outline layer (the admin 1 lines,
the boundary overlay, the disputed lines, and any further one a caller paints).
``ADMIN1_OUTLINE``, ``BOUNDARY_OUTLINE`` and ``DISPUTED_OUTLINE`` are its
arguments for each of the three layers of ``map_cell_painter``.

Painters never touch the aspect: geopandas is told to leave
it (``aspect=None``) and the raster is drawn at the aspect the Axes has. The
LAYOUT sets it explicitly and derives the cell box to match the extent ("no
automatic anything", .claude/DECISIONS.md 2026-08-02) — a mismatched box
letterboxes visibly and the layout's guard raises.
"""

from __future__ import annotations

import copy as _copy

import cartopy.crs as ccrs
import cartopy.feature as cfeature
import numpy as np

from idd_figures.lib.painters.annotations import panel_letter as _panel_letter
from idd_figures.lib.styles import style_kwargs

__all__ = [
    "ADMIN1_OUTLINE",
    "BOUNDARY_OUTLINE",
    "DISPUTED_OUTLINE",
    "basemap_painter",
    "choropleth_painter",
    "map_cell_painter",
    "outline_painter",
    "raster_painter",
]

_PC = ccrs.PlateCarree()

# concern-dict vocabularies (lib.styles): keys the caller writes -> painter kwargs
_LINE = {
    "color": "color",
    "linewidth": "linewidth",
    "linestyle": "linestyle",
    "alpha": "alpha",
    "zorder": "zorder",
}
_FEATURE_LINE = {  # cartopy features take edgecolor, not color
    "color": "edgecolor",
    "linewidth": "linewidth",
    "linestyle": "linestyle",
    "alpha": "alpha",
    "zorder": "zorder",
}
_FILL = {
    "color": "color",
    "alpha": "alpha",
    "edgecolor": "edgecolor",
    "linewidth": "linewidth",
    "zorder": "zorder",
}
_POLY = {  # the choropleth's polygons
    "edgecolor": "edgecolor",
    "linewidth": "linewidth",
    "zorder": "zorder",
    "antialiased": "antialiased",
}
_MISSING = {  # polygons without a value: fill, hatch and outline
    "color": "missing_color",
    "hatch": "missing_hatch",
    "edgecolor": "missing_edgecolor",
    "linewidth": "missing_linewidth",
}


OCEAN_COLOR = "#A6B6DC"
OCEAN_ALPHA = 0.5

# outline_painter's arguments for the three outline layers of map_cell_painter, as each
# is drawn when its style dict gives nothing
ADMIN1_OUTLINE = {"color": "darkgrey", "linewidth": 0.25, "zorder": 1}
BOUNDARY_OUTLINE = {"color": "black", "linewidth": 0.5, "zorder": 3}
DISPUTED_OUTLINE = {
    "color": "darkgrey",
    "linewidth": 0.25,
    "linestyle": "--",
    "alpha": 1.0,
    "zorder": 3,
}


def outline_painter(
    ax,
    gdf,
    *,
    color="black",
    linewidth=0.5,
    linestyle="-",
    alpha=None,
    zorder=3,
):
    """Draw the outlines of the shapes in ``gdf`` as lines; return ``ax``.

    The one painter of a map's outline layers, whatever the layer is: country
    lines over the data, a finer division under or over it, disputed boundaries.
    ``zorder`` is the level the lines are drawn at (the data's default is 2 and
    the default here, 3, is over it). An empty frame draws nothing.

    Every line of ``gdf`` is drawn. A layer that reaches past the map's extent
    and is cut to it beforehand (:func:`idd_figures.lib.helpers.maps.clip_to_extent`)
    hands the renderer less; cut lines, not polygons: a polygon cut by the
    extent's box gets the box's edge as part of its outline.

    ``map_cell_painter`` draws three layers with it, each with its own
    arguments: ``ADMIN1_OUTLINE``, ``BOUNDARY_OUTLINE`` and ``DISPUTED_OUTLINE``
    (``outline_painter(ax, gdf, **DISPUTED_OUTLINE)`` is the dashed grey line).
    """
    if len(gdf):
        gdf.boundary.plot(
            ax=ax,
            color=color,
            linewidth=linewidth,
            linestyle=linestyle,
            alpha=alpha,
            transform=_PC,
            zorder=zorder,
            aspect=None,
        )
    return ax


def basemap_painter(
    ax,
    *,
    ocean=True,
    lakes=False,
    ocean_color=OCEAN_COLOR,
    ocean_alpha=OCEAN_ALPHA,
    coastlines=False,
    borders=False,
    base_admin_gdf=None,
    admin1_gdf=None,
    admin_backdrop_color="lightgrey",
    coastline_style=None,
    border_style=None,
    admin1_style=None,
    backdrop_style=None,
):
    """Draw the optional ocean / coastlines / borders / grey admin backdrop of a map.

    The extent of ``ax`` is set before this is called (the cell's; see the module
    docstring). ``base_admin_gdf`` is drawn as
    a light-grey filled backdrop (the "no-data" base), ``admin1_gdf`` as thin outlines.
    ``ocean``/``lakes``/``coastlines``/``borders`` use Natural Earth data (network on first
    use), so they can be toggled off for offline/preview rendering. With ``ocean="fill"``
    the ocean is the Axes' own background in ``ocean_color`` instead (no Natural Earth,
    offline-safe; land covers it, so anything undrawn reads as water): a face colour is
    the cell's to set, so the painter then draws no ocean. ``lakes`` is drawn above
    the data so inland water bodies read as water rather than filled land. The ``*_style``
    dicts (``lib.styles`` vocabulary: color/linewidth/linestyle/alpha/zorder, plus edgecolor
    for the backdrop fill) override the drawn defaults per concern, key by key. The backdrop
    and the admin 1 outlines (:func:`outline_painter`) are at level 1, under the data,
    unless their ``zorder`` key gives another.
    """
    if ocean and ocean != "fill":
        ax.add_feature(cfeature.OCEAN, facecolor=ocean_color, alpha=ocean_alpha, zorder=0)
    if lakes:
        # drawn ABOVE the data (zorder 5 > data 2) so inland water reads as water, not filled land
        ax.add_feature(cfeature.LAKES, facecolor=ocean_color, alpha=ocean_alpha, zorder=5)
    if coastlines:
        ax.coastlines(
            **{"linewidth": 0.5, **style_kwargs(coastline_style, _LINE, "coastline_style")}
        )
    if borders:
        kw = {"linewidth": 0.3, "edgecolor": "gray"}
        kw.update(style_kwargs(border_style, _FEATURE_LINE, "border_style"))
        ax.add_feature(cfeature.BORDERS, **kw)
    if base_admin_gdf is not None:
        kw = {"color": admin_backdrop_color, "edgecolor": "black", "linewidth": 0, "zorder": 1}
        kw.update(style_kwargs(backdrop_style, _FILL, "backdrop_style"))
        base_admin_gdf.plot(ax=ax, transform=_PC, aspect=None, **kw)
    if admin1_gdf is not None:
        kw = {**ADMIN1_OUTLINE, **style_kwargs(admin1_style, _LINE, "admin1_style")}
        outline_painter(ax, admin1_gdf, **kw)
    return ax


def choropleth_painter(
    ax,
    gdf,
    *,
    value_col,
    cmap,
    norm,
    boundary_gdf=None,
    boundary_color="black",
    boundary_lw=0.5,
    edgecolor=None,
    linewidth=0,
    missing_color=None,
    zorder=2,
    boundary_zorder=3,
    missing_hatch=None,
    missing_edgecolor=None,
    missing_linewidth=None,
    antialiased=None,
):
    """Fill polygons in ``gdf`` by ``value_col`` (binned via ``cmap``/``norm``); return ``ax``.

    Admin-agnostic: works for any level — it's just whichever GeoDataFrame you pass.
    ``boundary_gdf`` overlays outlines (e.g. admin0) on top with
    :func:`outline_painter`, at ``boundary_zorder``
    (3, one level over the default fill; a fill raised with ``zorder`` needs it
    raised too). ``antialiased`` is matplotlib's, for the fill and the fill of the
    polygons without a value (None leaves matplotlib's default, on); with
    ``antialiased=False`` neighbouring polygons drawn with no edge show no pale
    seam between them in a raster output. ``missing_color`` fills
    polygons whose value is NaN (else they fall through to the basemap backdrop).
    ``missing_hatch`` (a matplotlib hatch, ``"///"``) hatches them and
    ``missing_edgecolor`` / ``missing_linewidth`` outline them; a hatch is drawn in
    the edge colour (``"0.3"`` unless given), and without a ``missing_color`` the
    fill stays transparent, so the backdrop shows under the hatch.
    """
    plot_kw = {
        "column": value_col,
        "ax": ax,
        "cmap": cmap,
        "norm": norm,
        "legend": False,
        "edgecolor": edgecolor,
        "linewidth": linewidth,
        "transform": _PC,
        "zorder": zorder,
        "aspect": None,  # geopandas then leaves the Axes' aspect as the cell set it
    }
    if antialiased is not None:
        plot_kw["antialiased"] = antialiased  # geopandas passes it to the missing fill too
    missing = {
        key: value
        for key, value in (
            ("color", missing_color),
            ("hatch", missing_hatch),
            ("edgecolor", missing_edgecolor),
            ("linewidth", missing_linewidth),
        )
        if value is not None
    }
    if missing:
        if "hatch" in missing:
            missing.setdefault("edgecolor", "0.3")
        missing.setdefault("color", "none")
        plot_kw["missing_kwds"] = missing
    gdf.plot(**plot_kw)
    if boundary_gdf is not None:
        outline_painter(
            ax, boundary_gdf, color=boundary_color, linewidth=boundary_lw, zorder=boundary_zorder
        )
    return ax


def raster_painter(
    ax,
    data2d,
    *,
    extent,
    cmap,
    norm=None,
    vmin=None,
    vmax=None,
    masked_color=None,
    masked_alpha=1.0,
    origin="upper",
    zorder=2,
    boundary_gdf=None,
    boundary_color="black",
    boundary_lw=0.5,
    boundary_zorder=3,
):
    """imshow a 2-D array on the GeoAxes; return ``ax``.

    Two modes: **binned** — ``data2d`` holds integer bin indices, pass a ListedColormap +
    ``vmin=0``/``vmax=n-1``; **continuous** — ``data2d`` holds raw values, pass a continuous
    ``cmap`` + ``norm``. ``extent`` is the DATA extent ``[lon_min, lon_max, lat_min, lat_max]``
    (may differ from the axes view). ``masked_color`` colours NaN/no-data pixels (via
    ``set_bad``); default leaves them transparent (legacy behaviour — ocean shows through).
    Accepts numpy arrays or xarray DataArrays. ``boundary_gdf`` overlays outlines
    (:func:`outline_painter`) at ``boundary_zorder`` (3, one level over the default
    image; an image raised with ``zorder`` needs it raised too).
    """
    arr = data2d.values if hasattr(data2d, "values") else np.asarray(data2d)
    if masked_color is not None:
        cmap = _copy.copy(cmap)
        cmap.set_bad(color=masked_color, alpha=masked_alpha)
    kw = {"cmap": cmap, "transform": _PC, "extent": extent, "origin": origin, "zorder": zorder}
    # Axes.imshow sets the Axes' aspect to whatever it is passed (matplotlib's
    # "image.aspect" setting when nothing is): it is passed the one the Axes has.
    kw["aspect"] = ax.get_aspect()
    if norm is not None:
        kw["norm"] = norm
    else:
        kw["vmin"], kw["vmax"] = vmin, vmax
    ax.imshow(arr, **kw)
    if boundary_gdf is not None:
        outline_painter(
            ax, boundary_gdf, color=boundary_color, linewidth=boundary_lw, zorder=boundary_zorder
        )
    return ax


def map_cell_painter(
    ax,
    _data=None,
    *,
    extent,
    gdf=None,
    value_col=None,
    raster=None,
    raster_extent=None,
    cmap=None,
    norm=None,
    base_admin_gdf=None,
    admin1_gdf=None,
    boundary_gdf=None,
    disputed_gdf=None,
    ocean=True,
    lakes=False,
    coastlines=False,
    borders=False,
    masked_color=None,
    masked_alpha=1.0,
    missing_color=None,
    draw_data=True,
    panel_letter=None,
    panel_letter_fontsize=24,
    ocean_style=None,
    backdrop_style=None,
    coastline_style=None,
    border_style=None,
    admin1_style=None,
    boundary_style=None,
    poly_style=None,
    disputed_style=None,
    letter_style=None,
    missing_style=None,
):
    """ONE complete map cell: basemap + (choropleth | raster) + outlines + letter.

    The composite painter both ``map_panel`` and ``map_facet`` paint into a
    layout-created GeoAxes (``_data`` exists so ``paint(map_cell_painter, None,
    ...)`` works directly). ``draw_data=False`` skips the expensive data draw
    for layout iteration. Never touches aspect or the Figure. ``extent`` is the
    extent the cell has set on ``ax`` (the painter sets none): a raster given
    without its own extent fills it. ``disputed_gdf`` is drawn as given: it is
    cut to the extent before this is called
    (:func:`idd_figures.lib.helpers.maps.clip_to_extent`; ``map_cell``,
    ``map_panel`` and ``map_facet`` do it).

    Every drawn style is reachable through its concern dict (``lib.styles``
    vocabulary, unknown keys raise): ``ocean_style`` {color, alpha} (also fills
    lakes), ``backdrop_style`` {color, alpha, edgecolor, linewidth, zorder},
    ``coastline_style``/``border_style`` {color, linewidth, linestyle, alpha,
    zorder}, the three outline layers ``admin1_style`` (``admin1_gdf``),
    ``boundary_style`` (the ``boundary_gdf`` overlay) and ``disputed_style``
    likewise, ``poly_style`` {edgecolor, linewidth, zorder, antialiased} (the
    choropleth's polygons, those without a value included), ``missing_style``
    {color, hatch, edgecolor, linewidth} (choropleth polygons without a value;
    its ``color`` wins over ``missing_color``), ``letter_style`` (matplotlib text
    kwargs, plus x/y in axes fraction). Unset keys keep the painter defaults.

    A layer's ``zorder`` key is the level it is drawn at (the module docstring
    lists the levels a map has without one). The three outline layers are one
    painter, :func:`outline_painter`, with ``ADMIN1_OUTLINE``,
    ``BOUNDARY_OUTLINE`` and ``DISPUTED_OUTLINE`` under each layer's style dict.
    The boundary overlay is drawn with the data, as the data painters draw it:
    not without a ``gdf`` or ``raster``, and not when ``draw_data`` is False.
    The letter is :func:`idd_figures.lib.painters.annotations.panel_letter`.
    """
    basemap_painter(
        ax,
        ocean=ocean,
        lakes=lakes,
        coastlines=coastlines,
        borders=borders,
        base_admin_gdf=base_admin_gdf,
        admin1_gdf=admin1_gdf,
        coastline_style=coastline_style,
        border_style=border_style,
        admin1_style=admin1_style,
        backdrop_style=backdrop_style,
        **style_kwargs(
            ocean_style, {"color": "ocean_color", "alpha": "ocean_alpha"}, "ocean_style"
        ),
    )
    boundary_kw = {**BOUNDARY_OUTLINE, **style_kwargs(boundary_style, _LINE, "boundary_style")}
    disputed_kw = {**DISPUTED_OUTLINE, **style_kwargs(disputed_style, _LINE, "disputed_style")}
    if draw_data:
        if gdf is not None:
            choropleth_painter(
                ax,
                gdf,
                value_col=value_col,
                cmap=cmap,
                norm=norm,
                **{
                    "missing_color": missing_color,
                    **style_kwargs(missing_style, _MISSING, "missing_style"),
                },
                **style_kwargs(poly_style, _POLY, "poly_style"),
            )
        elif raster is not None:
            raster_painter(
                ax,
                raster,
                extent=raster_extent or extent,
                cmap=cmap,
                norm=norm,
                masked_color=masked_color,
                masked_alpha=masked_alpha,
            )
        if boundary_gdf is not None and (gdf is not None or raster is not None):
            outline_painter(ax, boundary_gdf, **boundary_kw)
        if disputed_gdf is not None:
            outline_painter(ax, disputed_gdf, **disputed_kw)
    if panel_letter:
        # letter_style: matplotlib text kwargs, passed verbatim, plus x/y in axes fraction
        _panel_letter(
            ax, letter=panel_letter, **{"fontsize": panel_letter_fontsize, **(letter_style or {})}
        )
    return ax
