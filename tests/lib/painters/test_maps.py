"""Unit tests for the map painters. cartopy/geopandas are conda-provided; skip cleanly
if absent. Ocean/coastlines/borders are toggled OFF to avoid Natural-Earth downloads."""

import pytest

pytest.importorskip("cartopy")
pytest.importorskip("geopandas")

import cartopy.crs as ccrs
import matplotlib.pyplot as plt
from matplotlib import colormaps
from matplotlib.colors import ListedColormap

from idd_figures.lib import example_data as ed
from idd_figures.lib.bins import categorical_from_bins
from idd_figures.lib.colors import binned_colormap
from idd_figures.lib.painters.maps import (
    basemap_painter,
    choropleth_painter,
    disputed_boundary_painter,
    raster_painter,
)

_BINS = [0, 25, 50, 75, 100]


def _geoax():
    fig = plt.figure(figsize=(6, 4))
    ax = fig.add_subplot(projection=ccrs.PlateCarree())
    return fig, ax


def test_basemap_sets_no_extent_and_takes_none():
    fig, ax = _geoax()
    ax.set_extent([0, 6, 0, 4], crs=ccrs.PlateCarree())  # the cell's
    out = basemap_painter(ax, ocean=False)
    assert out is ax
    x0, x1 = ax.get_xlim()
    assert round(x0) == 0
    assert round(x1) == 6
    removed = {"extent": [0, 6, 0, 4]}
    with pytest.raises(TypeError, match="extent"):
        basemap_painter(ax, ocean=False, **removed)
    plt.close(fig)


def test_basemap_ocean_fill_draws_nothing_and_leaves_the_background_to_the_cell():
    fig, ax = _geoax()
    before = ax.get_facecolor()
    basemap_painter(ax, ocean="fill", ocean_color="#A6B6DC", ocean_alpha=0.5)
    assert ax.get_facecolor() == before  # a face colour is the cell's (map_axes_calls)
    # the fill mode adds no Natural Earth feature (offline-safe)
    assert not ax.artists
    assert not ax.collections
    plt.close(fig)


def test_basemap_grey_backdrop_draws():
    gdf = ed.make_admin_polygons()
    fig, ax = _geoax()
    basemap_painter(ax, ocean=False, base_admin_gdf=gdf)
    assert len(ax.collections) >= 1
    plt.close(fig)


def test_choropleth_fills_and_outlines():
    gdf = ed.make_admin_polygons()
    cmap, norm, _ = binned_colormap(_BINS)
    fig, ax = _geoax()
    choropleth_painter(ax, gdf, value_col="value", cmap=cmap, norm=norm, boundary_gdf=gdf)
    assert len(ax.collections) >= 2  # fill + boundary
    plt.close(fig)


def test_the_boundary_overlay_sits_at_its_own_level():
    gdf = ed.make_admin_polygons()
    cmap, norm, _ = binned_colormap(_BINS)
    fig, ax = _geoax()
    choropleth_painter(ax, gdf, value_col="value", cmap=cmap, norm=norm, boundary_gdf=gdf)
    fill, overlay = ax.collections[0], ax.collections[-1]
    assert (fill.get_zorder(), overlay.get_zorder()) == (2, 3)  # the outlines over the fill
    plt.close(fig)

    fig, ax = _geoax()
    choropleth_painter(
        ax,
        gdf,
        value_col="value",
        cmap=cmap,
        norm=norm,
        boundary_gdf=gdf,
        zorder=5,
        boundary_zorder=5.5,
    )
    fill, overlay = ax.collections[0], ax.collections[-1]
    assert (fill.get_zorder(), overlay.get_zorder()) == (5, 5.5)
    plt.close(fig)

    arr, extent = ed.make_raster()
    fig, ax = _geoax()
    look = {"extent": extent, "cmap": colormaps["viridis"], "vmin": 0, "vmax": 100}
    raster_painter(ax, arr, boundary_gdf=gdf, **look)
    assert (ax.images[0].get_zorder(), ax.collections[-1].get_zorder()) == (2, 3)
    raster_painter(ax, arr, boundary_gdf=gdf, zorder=6, boundary_zorder=8, **look)
    assert (ax.images[-1].get_zorder(), ax.collections[-1].get_zorder()) == (6, 8)
    plt.close(fig)


def test_raster_continuous():
    arr, extent = ed.make_raster()
    fig, ax = _geoax()
    raster_painter(ax, arr, extent=extent, cmap=colormaps["viridis"], vmin=0, vmax=100)
    assert len(ax.images) == 1
    plt.close(fig)


def test_raster_binned_with_mask():
    arr, extent = ed.make_raster()
    _, _, colors = binned_colormap(_BINS)
    idx = categorical_from_bins(arr, _BINS)  # integer bin indices, NaN elsewhere
    fig, ax = _geoax()
    raster_painter(
        ax,
        idx,
        extent=extent,
        cmap=ListedColormap(colors),
        vmin=0,
        vmax=len(colors) - 1,
        masked_color="#f0f0f0",
    )
    assert len(ax.images) == 1
    plt.close(fig)


def test_map_cell_boundary_style_reaches_the_overlay():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.painters.maps import map_cell_painter

    gdf = make_synthetic_continents()
    cmap, norm, _ = binned_colormap(_BINS)
    fig, ax = _geoax()
    map_cell_painter(
        ax,
        extent=SYNTHETIC_EXTENT,
        gdf=gdf,
        value_col="value",
        cmap=cmap,
        norm=norm,
        boundary_gdf=gdf,
        ocean=False,
        boundary_style={"linewidth": 1.2, "color": "red"},
    )
    overlay = ax.collections[-1]  # boundary overlay draws last (zorder above the data)
    assert overlay.get_linewidths()[0] == 1.2
    plt.close(fig)


def test_map_cell_letter_style_overrides_defaults():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT
    from idd_figures.lib.painters.maps import map_cell_painter

    fig, ax = _geoax()
    map_cell_painter(
        ax,
        extent=SYNTHETIC_EXTENT,
        ocean=False,
        draw_data=False,
        panel_letter="A",
        letter_style={"fontsize": 30, "color": "blue", "x": 0.5},
    )
    (txt,) = [t for t in ax.texts if t.get_text() == "A"]
    assert txt.get_fontsize() == 30
    assert txt.get_position()[0] == 0.5
    plt.close(fig)


def test_map_cell_unknown_style_key_raises():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT
    from idd_figures.lib.painters.maps import map_cell_painter

    fig, ax = _geoax()
    with pytest.raises(ValueError, match="ocean_style: unknown style keys"):
        map_cell_painter(ax, extent=SYNTHETIC_EXTENT, ocean=False, ocean_style={"colour": "red"})
    plt.close(fig)


def test_basemap_admin1_style_overrides_hardcoded_default():
    from idd_figures.lib.geo_fixture import make_synthetic_continents

    gdf = make_synthetic_continents()
    fig, ax = _geoax()
    basemap_painter(
        ax,
        ocean=False,
        admin1_gdf=gdf,
        admin1_style={"linewidth": 0.9},
    )
    assert ax.collections[-1].get_linewidths()[0] == 0.9
    plt.close(fig)


def test_disputed_draws_every_line_it_is_given_and_cuts_nothing():
    gdf = ed.make_admin_polygons()  # reuse polygons as stand-in disputed boundaries
    fig, ax = _geoax()
    disputed_boundary_painter(ax, gdf)
    (lines,) = ax.collections
    assert len(lines.get_paths()) == len(gdf)  # the cut to the extent is the caller's
    removed = {"extent": [0, 3, 0, 2]}
    with pytest.raises(TypeError, match="extent"):
        disputed_boundary_painter(ax, gdf, **removed)
    plt.close(fig)


def test_disputed_draws_nothing_for_an_empty_frame():
    fig, ax = _geoax()
    disputed_boundary_painter(ax, ed.make_admin_polygons().iloc[:0])
    assert not ax.collections
    plt.close(fig)


def test_the_map_painters_leave_the_aspect_as_the_cell_set_it():
    import numpy as np

    gdf = ed.make_admin_polygons()
    cmap, norm, _ = binned_colormap(_BINS)
    column = next(name for name in gdf.columns if name != "geometry")
    for adjustable in ("box", "datalim"):
        fig, ax = _geoax()
        ax.set_extent([0, 6, 0, 4], crs=ccrs.PlateCarree())
        ax.set_aspect(2.5, adjustable=adjustable)
        basemap_painter(ax, ocean=False, base_admin_gdf=gdf, admin1_gdf=gdf)
        choropleth_painter(ax, gdf, value_col=column, cmap=cmap, norm=norm, boundary_gdf=gdf)
        raster_painter(
            ax,
            np.arange(6.0).reshape(2, 3),
            extent=[0, 6, 0, 4],
            cmap=cmap,
            norm=norm,
            boundary_gdf=gdf,
        )
        disputed_boundary_painter(ax, gdf)
        assert ax.get_aspect() == 2.5
        assert ax.get_adjustable() == adjustable
        plt.close(fig)


def _synthetic_with_a_missing_value():
    import numpy as np

    from idd_figures.lib.geo_fixture import make_synthetic_continents

    gdf = make_synthetic_continents()
    gdf.loc[0, "value"] = np.nan
    return gdf


def test_choropleth_missing_color_alone_is_a_flat_fill():
    from matplotlib.colors import to_rgba

    cmap, norm, _ = binned_colormap(_BINS)
    fig, ax = _geoax()
    choropleth_painter(
        ax,
        _synthetic_with_a_missing_value(),
        value_col="value",
        cmap=cmap,
        norm=norm,
        missing_color="lightgrey",
    )
    data, missing = ax.collections
    assert len(data.get_paths()) == 5
    assert tuple(missing.get_facecolor()[0]) == to_rgba("lightgrey")
    assert missing.get_hatch() is None
    plt.close(fig)


def test_choropleth_missing_hatch_outline_and_default_hatch_colour():
    from matplotlib.colors import to_rgba

    cmap, norm, _ = binned_colormap(_BINS)
    gdf = _synthetic_with_a_missing_value()
    fig, ax = _geoax()
    choropleth_painter(
        ax,
        gdf,
        value_col="value",
        cmap=cmap,
        norm=norm,
        missing_color="lightgrey",
        missing_hatch="///",
        missing_linewidth=0.3,
    )
    missing = ax.collections[-1]
    assert missing.get_hatch() == "///"
    assert tuple(missing.get_facecolor()[0]) == to_rgba("lightgrey")
    assert tuple(missing.get_edgecolor()[0]) == to_rgba("0.3")  # the hatch's default colour
    assert missing.get_linewidth()[0] == 0.3
    plt.close(fig)

    # a hatch with no fill: the face stays transparent so the backdrop shows under it
    fig, ax = _geoax()
    choropleth_painter(
        ax,
        gdf,
        value_col="value",
        cmap=cmap,
        norm=norm,
        missing_hatch="xx",
        missing_edgecolor="red",
    )
    missing = ax.collections[-1]
    assert len(missing.get_facecolor()) == 0
    assert tuple(missing.get_edgecolor()[0]) == to_rgba("red")
    plt.close(fig)


def test_choropleth_without_missing_options_draws_no_missing_layer():
    cmap, norm, _ = binned_colormap(_BINS)
    fig, ax = _geoax()
    choropleth_painter(
        ax, _synthetic_with_a_missing_value(), value_col="value", cmap=cmap, norm=norm
    )
    assert len(ax.collections) == 1
    plt.close(fig)


def test_map_cell_missing_style_reaches_the_choropleth_and_wins_over_missing_color():
    from matplotlib.colors import to_rgba

    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT
    from idd_figures.lib.painters.maps import map_cell_painter

    cmap, norm, _ = binned_colormap(_BINS)
    fig, ax = _geoax()
    map_cell_painter(
        ax,
        extent=SYNTHETIC_EXTENT,
        gdf=_synthetic_with_a_missing_value(),
        value_col="value",
        cmap=cmap,
        norm=norm,
        ocean=False,
        missing_color="white",
        missing_style={"color": "lightgrey", "hatch": "///", "edgecolor": "0.5"},
    )
    missing = ax.collections[-1]
    assert tuple(missing.get_facecolor()[0]) == to_rgba("lightgrey")
    assert missing.get_hatch() == "///"
    assert tuple(missing.get_edgecolor()[0]) == to_rgba("0.5")
    plt.close(fig)


def test_map_cell_missing_style_rejects_unknown_keys():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT
    from idd_figures.lib.painters.maps import map_cell_painter

    cmap, norm, _ = binned_colormap(_BINS)
    fig, ax = _geoax()
    with pytest.raises(ValueError, match="missing_style"):
        map_cell_painter(
            ax,
            extent=SYNTHETIC_EXTENT,
            gdf=_synthetic_with_a_missing_value(),
            value_col="value",
            cmap=cmap,
            norm=norm,
            ocean=False,
            missing_style={"pattern": "///"},
        )
    plt.close(fig)
