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
    ADMIN1_OUTLINE,
    BOUNDARY_OUTLINE,
    DISPUTED_OUTLINE,
    basemap_painter,
    choropleth_painter,
    outline_painter,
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


def test_the_outline_painter_draws_every_line_it_is_given_and_cuts_nothing():
    gdf = ed.make_admin_polygons()
    fig, ax = _geoax()
    assert outline_painter(ax, gdf) is ax
    (lines,) = ax.collections
    assert len(lines.get_paths()) == len(gdf)  # the cut to the extent is the caller's
    removed = {"extent": [0, 3, 0, 2]}
    with pytest.raises(TypeError, match="extent"):
        outline_painter(ax, gdf, **removed)
    plt.close(fig)


def test_the_outline_painter_draws_nothing_for_an_empty_frame():
    fig, ax = _geoax()
    outline_painter(ax, ed.make_admin_polygons().iloc[:0])
    assert not ax.collections
    plt.close(fig)


def _look(lines):
    """A line layer as drawn: colour, width, whether it is dashed, level."""
    dashed = lines.get_linestyle()[0][1] is not None
    return (tuple(lines.get_edgecolor()[0]), lines.get_linewidths()[0], dashed, lines.get_zorder())


def test_the_outline_painter_draws_the_look_and_the_level_it_is_given():
    from matplotlib.colors import to_rgba

    gdf = ed.make_admin_polygons()
    fig, ax = _geoax()
    outline_painter(ax, gdf)
    outline_painter(ax, gdf, color="red", linewidth=1.5, linestyle=":", alpha=0.5, zorder=2.5)
    outline_painter(ax, gdf, **DISPUTED_OUTLINE)
    plain, styled, disputed = ax.collections
    assert _look(plain) == (to_rgba("black"), 0.5, False, 3)  # over the data, which is at 2
    assert _look(styled) == (to_rgba("red", 0.5), 1.5, True, 2.5)
    assert _look(disputed) == (to_rgba("darkgrey"), 0.25, True, 3)  # the dashed grey line
    plt.close(fig)


def _every_layer(**styles):
    """A map with each of its layers on a frame of its own length, to tell them apart."""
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
        base_admin_gdf=gdf,
        admin1_gdf=gdf,
        boundary_gdf=gdf,
        disputed_gdf=gdf,
        ocean=False,
        **styles,
    )
    return fig, ax


def test_map_cell_draws_its_three_outline_layers_with_the_one_painter_and_their_own_looks():
    from matplotlib.colors import to_rgba

    fig, ax = _every_layer()
    backdrop, admin1, fill, boundary, disputed = ax.collections
    assert (backdrop.get_zorder(), fill.get_zorder()) == (1, 2)
    assert _look(admin1) == (to_rgba("darkgrey"), 0.25, False, 1)
    assert _look(boundary) == (to_rgba("black"), 0.5, False, 3)
    assert _look(disputed) == (to_rgba("darkgrey"), 0.25, True, 3)
    assert ADMIN1_OUTLINE == {"color": "darkgrey", "linewidth": 0.25, "zorder": 1}
    assert BOUNDARY_OUTLINE == {"color": "black", "linewidth": 0.5, "zorder": 3}
    assert DISPUTED_OUTLINE["linestyle"] == "--"
    plt.close(fig)


def test_each_map_layers_level_is_the_zorder_key_of_its_style():
    fig, ax = _every_layer(
        backdrop_style={"zorder": 0.5},
        admin1_style={"zorder": 2.5},
        poly_style={"zorder": 2.2},
        boundary_style={"zorder": 4, "linestyle": ":", "alpha": 0.5},
        disputed_style={"zorder": 6},
    )
    assert [c.get_zorder() for c in ax.collections] == [0.5, 2.5, 2.2, 4, 6]
    boundary = ax.collections[3]
    assert _look(boundary)[2]  # the overlay takes a line style now, as the other outlines do
    assert boundary.get_edgecolor()[0][3] == 0.5
    plt.close(fig)
    # the admin 1 outlines over the fill and under the boundary, which is the one key
    fig, ax = _every_layer(admin1_style={"zorder": 2.5})
    assert [c.get_zorder() for c in ax.collections] == [1, 2.5, 2, 3, 3]
    plt.close(fig)


def test_basemap_lines_take_a_level_too():
    gdf = ed.make_admin_polygons()
    fig, ax = _geoax()
    basemap_painter(
        ax,
        ocean=False,
        base_admin_gdf=gdf,
        admin1_gdf=gdf,
        backdrop_style={"zorder": 1.5},
        admin1_style={"zorder": 4},
    )
    assert [c.get_zorder() for c in ax.collections] == [1.5, 4]
    with pytest.raises(ValueError, match=r"admin1_style: unknown style keys \['level'\]"):
        basemap_painter(ax, ocean=False, admin1_gdf=gdf, admin1_style={"level": 4})
    plt.close(fig)


def test_the_boundary_overlay_of_a_map_cell_goes_with_the_data():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.painters.maps import map_cell_painter

    gdf = make_synthetic_continents()
    cmap, norm, _ = binned_colormap(_BINS)
    data = {"gdf": gdf, "value_col": "value", "cmap": cmap, "norm": norm}
    counts = []
    for options in ({}, {**data, "draw_data": False}, data):
        fig, ax = _geoax()
        map_cell_painter(ax, extent=SYNTHETIC_EXTENT, boundary_gdf=gdf, ocean=False, **options)
        counts.append(len(ax.collections))
        plt.close(fig)
    assert counts == [0, 0, 2]  # no data layer, a preview, the fill and its overlay


def test_poly_style_antialiased_reaches_the_fill_and_the_missing_fill():
    import numpy as np

    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.painters.maps import map_cell_painter

    gdf = make_synthetic_continents()
    gdf.loc[gdf.index[0], "value"] = np.nan
    cmap, norm, _ = binned_colormap(_BINS)
    drawn = {}
    for name, poly_style in (("default", None), ("off", {"antialiased": False})):
        fig, ax = _geoax()
        map_cell_painter(
            ax,
            extent=SYNTHETIC_EXTENT,
            gdf=gdf,
            value_col="value",
            cmap=cmap,
            norm=norm,
            ocean=False,
            missing_color="lightgrey",
            poly_style=poly_style,
        )
        fill, missing = ax.collections
        drawn[name] = (list(fill.get_antialiased()), list(missing.get_antialiased()))
        plt.close(fig)
    assert drawn["default"] == ([True], [True])  # matplotlib's own, when nothing is said
    assert drawn["off"] == ([False], [False])
    fig, ax = _geoax()
    choropleth_painter(ax, gdf, value_col="value", cmap=cmap, norm=norm, antialiased=False)
    assert list(ax.collections[0].get_antialiased()) == [False]
    plt.close(fig)


def test_map_cell_letter_is_the_panel_letter_painters():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT
    from idd_figures.lib.painters.maps import map_cell_painter

    fig, ax = _geoax()
    map_cell_painter(ax, extent=SYNTHETIC_EXTENT, ocean=False, draw_data=False, panel_letter="A")
    (letter,) = ax.texts
    assert letter.get_position() == (0.02, 0.98)
    assert letter.get_transform() == ax.transAxes
    assert (letter.get_fontsize(), letter.get_fontweight()) == (24, "bold")
    assert (letter.get_ha(), letter.get_va()) == ("left", "top")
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
        outline_painter(ax, gdf, **DISPUTED_OUTLINE)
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
