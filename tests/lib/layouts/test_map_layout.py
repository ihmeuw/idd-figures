"""Unit tests for the map layout (map_panel). cartopy/geopandas conda-provided; skip if absent."""

import pytest

pytest.importorskip("cartopy")
pytest.importorskip("geopandas")

import matplotlib.pyplot as plt
from matplotlib.figure import Figure

from idd_figures.lib.colors import binned_colormap
from idd_figures.lib.examples import exemplar_map_panel
from idd_figures.lib.layouts.maps import map_panel


def test_map_panel_builds_title_map_legend_legendtitle():
    fig = exemplar_map_panel()
    assert isinstance(fig, Figure)
    # rows: title / map / legend / legend-title (subtitle_h=0 omitted)
    assert len(fig.axes) == 4
    plt.close(fig)


def test_map_panel_aspect_locked_height():
    # extent 6 wide x 4 tall -> aspect 4/6; map row height = fig_width * aspect
    fig = exemplar_map_panel()
    fw, fh = fig.get_size_inches()
    assert fw == 8
    # fig_h = title(0.5) + map(8*4/6=5.333) + legend(0.75) + legend_title(0.25)
    assert abs(fh - (0.5 + 8 * 4 / 6 + 0.75 + 0.25)) < 1e-6
    plt.close(fig)


def test_world_choropleth_renders_if_ne_available():
    from idd_figures.lib.examples import exemplar_world_choropleth

    try:  # downloads Natural Earth admin0 on first use; skip cleanly if offline
        fig = exemplar_world_choropleth(ocean=False)
    except Exception as e:  # noqa: BLE001 -- network/data availability, not a logic error
        pytest.skip(f"Natural Earth admin0 unavailable: {type(e).__name__}: {e}")
    assert isinstance(fig, Figure)
    assert len(fig.axes) == 4
    plt.close(fig)


def test_map_panel_preview_skips_data():
    cmap, norm, colors = binned_colormap([0, 50, 100])
    fig = map_panel(
        extent=[0, 6, 0, 4],
        cmap=cmap,
        norm=norm,
        colors=colors,
        ocean=False,
        draw_data=False,
        title="preview",
    )
    assert isinstance(fig, Figure)
    plt.close(fig)


def test_map_panel_legend_title_above_and_below():
    cmap, norm, colors = binned_colormap([0, 50, 100])
    for pos in ("above", "below"):
        fig = map_panel(
            extent=[0, 6, 0, 4],
            cmap=cmap,
            norm=norm,
            colors=colors,
            ocean=False,
            title="t",
            legend_title="v",
            legend_title_pos=pos,
            draw_data=False,
        )
        assert isinstance(fig, Figure)
        assert len(fig.axes) == 4  # title / map / legend / legend-title
        plt.close(fig)


def test_pixel_map_renders_if_ne_available():
    from idd_figures.lib.examples import exemplar_pixel_map

    try:  # masks the field to NE country polygons (needs the admin0 download)
        fig = exemplar_pixel_map(ocean=False)
    except Exception as e:  # noqa: BLE001 -- network/data availability, not a logic error
        pytest.skip(f"Natural Earth admin0 unavailable: {type(e).__name__}: {e}")
    assert isinstance(fig, Figure)
    plt.close(fig)


def test_admin0_field_couples_raster_and_choropleth():
    import numpy as np

    from idd_figures.lib.example_data import make_admin0_field

    try:
        raster, extent, gdf = make_admin0_field(ny=60, nx=120)
    except Exception as e:  # noqa: BLE001 -- network/data availability
        pytest.skip(f"Natural Earth admin0 unavailable: {type(e).__name__}: {e}")
    assert extent == [-180, 180, -60, 90]  # Antarctica cropped -> matches the choropleth extent
    land = raster[np.isfinite(raster)]
    assert land.min() >= 0 and land.max() <= 100  # shared 0-100 domain (no negatives)
    vals = gdf["value"].dropna()
    assert len(vals) > 0 and float(vals.min()) >= 0 and float(vals.max()) <= 100
    plt.close("all")


def test_map_panel_named_axes_box_matches_extent_and_aspect_explicit():
    fig = map_panel(extent=[0, 6, 0, 4], ocean=False, draw_data=False)
    ax = fig.axes_by_name["map"]
    fw, fh = fig.get_size_inches()
    pos = ax.get_position(original=True)
    assert abs((pos.height * fh) / (pos.width * fw) - 4 / 6) < 1e-9  # box == extent aspect
    assert ax.get_aspect() == 1.0  # explicit, never "auto"
    plt.close(fig)


def test_map_panel_aspect_breaking_margins_raise():
    with pytest.raises(ValueError, match="aspect"):
        map_panel(
            extent=[0, 6, 0, 4],
            ocean=False,
            draw_data=False,
            margins={"left": 0.125, "right": 0.9, "top": 0.93, "bottom": 0.08},
        )


def test_map_panel_aspect_breaking_hspace_raises():
    cmap, norm, colors = binned_colormap([0, 50, 100])
    with pytest.raises(ValueError, match="aspect"):
        map_panel(
            extent=[0, 6, 0, 4],
            cmap=cmap,
            norm=norm,
            colors=colors,
            ocean=False,
            draw_data=False,
            title="t",
            hspace=0.3,
        )


def test_map_facet_rows_bars_aspect_and_names():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.maps import map_facet

    gdf = make_synthetic_continents()
    cmap, norm, _ = binned_colormap([0, 25, 50, 75, 100])
    p = {"gdf": gdf, "value_col": "value", "cmap": cmap, "norm": norm}
    fig = map_facet(
        [
            {
                "panels": [dict(p, title=t) for t in ("a", "b", "c")],
                "extent": SYNTHETIC_EXTENT,
                "cbar": "shared",
                "cbar_label": "value",
            },
            {
                "panels": [dict(p)],
                "extent": SYNTHETIC_EXTENT,
                "cbar": "each",
                "cbar_label": "value",
            },
        ],
        fig_width=12,
    )
    fw, fh = fig.get_size_inches()
    want = (SYNTHETIC_EXTENT[3] - SYNTHETIC_EXTENT[2]) / (SYNTHETIC_EXTENT[1] - SYNTHETIC_EXTENT[0])
    for nm in ("map:r0c0", "map:r0c1", "map:r0c2", "map:r1c0"):
        pos = fig.axes_by_name[nm].get_position(original=True)
        assert abs((pos.height * fh) / (pos.width * fw) - want) < 1e-9  # every box fits its extent
    bar = fig.axes_by_name["cbar:r0"].get_position(original=True)
    a = fig.axes_by_name["map:r0c0"].get_position(original=True)
    c = fig.axes_by_name["map:r0c2"].get_position(original=True)
    assert bar.x0 <= a.x0 + 1e-9  # shared bar cell = footprint of the served panels
    assert bar.x1 >= c.x1 - 1e-9
    assert "cbar:r1c0" in fig.axes_by_name  # "each" bars exist per panel
    plt.close(fig)


def test_map_facet_gaps_are_exactly_the_title_allowance_and_preview_marks():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.maps import map_facet

    gdf = make_synthetic_continents()
    cmap, norm, colors = binned_colormap([0, 25, 50, 75, 100])
    p = {"gdf": gdf, "value_col": "value", "cmap": cmap, "norm": norm, "colors": colors}
    title_h = 0.4
    fig = map_facet(
        [
            {"panels": [dict(p)], "extent": SYNTHETIC_EXTENT, "cbar": "shared"},
            {"panels": [dict(p), dict(p)], "extent": SYNTHETIC_EXTENT, "cbar": None},
        ],
        fig_width=10,
        panel_title_h=title_h,
        preview=True,
    )
    assert getattr(fig, "_idd_preview", False)  # save_figure will suffix _preview
    _fw, fh = fig.get_size_inches()
    top_map = fig.axes_by_name["map:r0c0"].get_position(original=True)
    bar = fig.axes_by_name["cbar:r0"].get_position(original=True)
    gap_in = (top_map.y0 - bar.y1) * fh
    assert abs(gap_in - title_h) < 1e-9  # inter-row gap == the EXPLICIT title allowance
    plt.close(fig)


def test_map_facet_row_cbar_band_thins_the_ramp():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.maps import map_facet

    gdf = make_synthetic_continents()
    cmap, norm, _ = binned_colormap([0, 50, 100])
    p = {"gdf": gdf, "value_col": "value", "cmap": cmap, "norm": norm}
    fig = map_facet(
        [
            {
                "panels": [dict(p)],
                "extent": SYNTHETIC_EXTENT,
                "cbar": "shared",
                "cbar_band": (0.70, 0.92),
                "cbar_h": 0.7,
            },
        ],
        fig_width=10,
    )
    cell_ax = fig.axes_by_name["cbar:r0"]
    ramp = cell_ax.child_axes[0].get_position()
    cell_pos = cell_ax.get_position(original=True)
    frac = ramp.height / cell_pos.height
    assert abs(frac - (0.92 - 0.70)) < 0.02  # ramp thickness follows the row override
    plt.close(fig)


def test_map_facet_title_band_is_its_own_cell_and_grows_fig_by_title_h():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.maps import map_facet

    gdf = make_synthetic_continents()
    cmap, norm, _ = binned_colormap([0, 50, 100])

    def rows():
        return [
            {
                "panels": [{"gdf": gdf, "value_col": "value", "cmap": cmap, "norm": norm}],
                "extent": SYNTHETIC_EXTENT,
                "cbar": "shared",
            }
        ]

    title_h, panel_title_h = 0.6, 0.4
    bare = map_facet(rows(), fig_width=10, panel_title_h=panel_title_h, preview=True)
    fig = map_facet(
        rows(),
        fig_width=10,
        title="Spec title",
        title_h=title_h,
        panel_title_h=panel_title_h,
        preview=True,
    )
    _, fh_bare = bare.get_size_inches()
    fw, fh = fig.get_size_inches()
    assert abs(fh - (fh_bare + title_h)) < 1e-9  # figure grows by EXACTLY the title allowance
    band = fig.axes_by_name["title"].get_position(original=True)
    assert abs((1 - band.y1) * fh) < 1e-9  # band is flush with the top: no margin slack above
    assert abs(band.height * fh - title_h) < 1e-9  # band height == declared inches
    top_map = fig.axes_by_name["map:r0c0"].get_position(original=True)
    gap_in = (band.y0 - top_map.y1) * fh
    assert abs(gap_in - panel_title_h) < 1e-9  # gap below band == the panel-title allowance
    want = (SYNTHETIC_EXTENT[3] - SYNTHETIC_EXTENT[2]) / (SYNTHETIC_EXTENT[1] - SYNTHETIC_EXTENT[0])
    assert abs((top_map.height * fh) / (top_map.width * fw) - want) < 1e-9  # aspect survives
    plt.close(bare)
    plt.close(fig)


def test_map_facet_cbar_ticks_pin_natural_units_on_log_ramp():
    import numpy as np
    from matplotlib.colors import LogNorm

    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.maps import map_facet

    gdf = make_synthetic_continents()
    ticks = [0.2, 0.5, 1, 2, 5, 10]
    labels = ["0.2", "0.5", "1", "2", "5", "10"]
    fig = map_facet(
        [
            {
                "panels": [
                    {"gdf": gdf, "value_col": "value", "cmap": "viridis", "norm": LogNorm(0.2, 10)}
                ],
                "extent": SYNTHETIC_EXTENT,
                "cbar": "shared",
                "cbar_label": "ratio",
                "cbar_ticks": ticks,
                "cbar_tick_labels": labels,
            }
        ],
        fig_width=10,
        preview=True,
    )
    cax = fig.axes_by_name["cbar:r0"].child_axes[0]  # the ramp inset inside the bar cell
    assert np.allclose(cax.get_xticks(), ticks)  # positions in data (natural) units
    assert [t.get_text() for t in cax.get_xticklabels()] == labels
    plt.close(fig)


def test_map_facet_per_panel_cbar_ticks_pin_each_bar_independently():
    import numpy as np
    from matplotlib.colors import LogNorm

    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.maps import map_facet

    gdf = make_synthetic_continents()
    ticks = [[0.2, 0.5, 1, 2, 5, 10], [50, 100, 500, 1000, 5000, 10000, 50000]]
    labels = [["0.2", "0.5", "1", "2", "5", "10"], ["50", "100", "500", "1k", "5k", "10k", "50k"]]
    fig = map_facet(
        [
            {
                "panels": [
                    {"gdf": gdf, "value_col": "value", "cmap": "viridis", "norm": LogNorm(0.2, 10)},
                    {
                        "gdf": gdf,
                        "value_col": "value",
                        "cmap": "viridis",
                        "norm": LogNorm(50, 50000),
                    },
                ],
                "extent": SYNTHETIC_EXTENT,
                "cbar": "each",
                "cbar_label": ["U5MR", "GDP"],
                "cbar_ticks": ticks,
                "cbar_tick_labels": labels,
            }
        ],
        fig_width=10,
        preview=True,
    )
    for j in range(2):
        cax = fig.axes_by_name[f"cbar:r0c{j}"].child_axes[0]
        assert np.allclose(cax.get_xticks(), ticks[j])  # each bar carries ITS OWN scale
        assert [t.get_text() for t in cax.get_xticklabels()] == labels[j]
    plt.close(fig)


def test_is_per_panel_reads_every_entry_not_just_the_first():
    from idd_figures.lib.layouts.maps import _is_per_panel

    assert _is_per_panel([[1, 2], [3, 4]])
    assert _is_per_panel([None, None, [1, 10, 100]])  # first bars pin nothing, last does
    assert _is_per_panel([[1, 10], None])
    assert not _is_per_panel([0.2, 1, 10])  # a flat tick list applies to every bar
    assert not _is_per_panel([None, None])  # nothing pinned anywhere is not per-panel
    assert not _is_per_panel(None)
    assert not _is_per_panel([])


def test_map_facet_per_panel_cbar_ticks_allow_none_for_unpinned_bars():
    """A mode="each" row can pin ticks on some bars only: None entries leave the others
    to matplotlib. Regression: a leading None used to make the whole list read as flat
    and crash in ``set_ticks``."""
    import numpy as np
    from matplotlib.colors import LogNorm

    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.maps import map_facet

    gdf = make_synthetic_continents()
    pinned = [50, 100, 500, 1000, 5000, 10000, 50000]
    pinned_labels = ["50", "100", "500", "1k", "5k", "10k", "50k"]
    fig = map_facet(
        [
            {
                "panels": [
                    {"gdf": gdf, "value_col": "value", "cmap": "viridis", "vmin": 0.0, "vmax": 1.0},
                    {
                        "gdf": gdf,
                        "value_col": "value",
                        "cmap": "viridis",
                        "norm": LogNorm(50, 50000),
                    },
                ],
                "extent": SYNTHETIC_EXTENT,
                "cbar": "each",
                "cbar_label": ["linear", "GDP"],
                "cbar_ticks": [None, pinned],
                "cbar_tick_labels": [None, pinned_labels],
            }
        ],
        fig_width=10,
        preview=True,
    )
    cax1 = fig.axes_by_name["cbar:r0c1"].child_axes[0]
    assert np.allclose(cax1.get_xticks(), pinned)
    assert [t.get_text() for t in cax1.get_xticklabels()] == pinned_labels
    cax0 = fig.axes_by_name["cbar:r0c0"].child_axes[0]
    assert len(cax0.get_xticks()) > 0  # default ticks, nothing pinned
    plt.close(fig)


def test_map_facet_per_panel_cbar_ticks_reject_shared_and_length_mismatch():
    from matplotlib.colors import LogNorm

    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.maps import map_facet

    gdf = make_synthetic_continents()
    p = {"gdf": gdf, "value_col": "value", "cmap": "viridis", "norm": LogNorm(0.2, 10)}
    with pytest.raises(ValueError, match='need cbar mode "each"'):
        map_facet(
            [
                {
                    "panels": [dict(p)],
                    "extent": SYNTHETIC_EXTENT,
                    "cbar": "shared",
                    "cbar_ticks": [[0.2, 1, 10]],
                }
            ]
        )
    with pytest.raises(ValueError, match="per-panel entries for"):
        map_facet(
            [
                {
                    "panels": [dict(p), dict(p)],
                    "extent": SYNTHETIC_EXTENT,
                    "cbar": "each",
                    "cbar_ticks": [[0.2, 1, 10]],
                }
            ]
        )


def test_map_facet_cbar_ticks_on_discrete_row_raise():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.maps import map_facet

    gdf = make_synthetic_continents()
    cmap, norm, colors = binned_colormap([0, 50, 100])
    with pytest.raises(ValueError, match="discrete rows use bin_labels"):
        map_facet(
            [
                {
                    "panels": [
                        {
                            "gdf": gdf,
                            "value_col": "value",
                            "cmap": cmap,
                            "norm": norm,
                            "colors": colors,
                        }
                    ],
                    "extent": SYNTHETIC_EXTENT,
                    "cbar": "shared",
                    "cbar_ticks": [0, 50, 100],
                }
            ]
        )


def test_map_facet_cbar_tick_labels_require_ticks():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.maps import map_facet

    gdf = make_synthetic_continents()
    cmap, norm, _ = binned_colormap([0, 50, 100])
    with pytest.raises(ValueError, match="requires cbar_ticks"):
        map_facet(
            [
                {
                    "panels": [{"gdf": gdf, "value_col": "value", "cmap": cmap, "norm": norm}],
                    "extent": SYNTHETIC_EXTENT,
                    "cbar": "shared",
                    "cbar_tick_labels": ["a", "b"],
                }
            ]
        )


def test_map_facet_style_cascade_figure_row_panel():
    # boundary linewidth: figure default 0.8; panel 1 overrides to 0.2; title fontsize
    # cascades figure -> panel the same way. Key-level merge: panel wins only the keys it sets.
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.maps import map_facet

    gdf = make_synthetic_continents()
    cmap, norm, _ = binned_colormap([0, 50, 100])
    p = {"gdf": gdf, "value_col": "value", "cmap": cmap, "norm": norm, "boundary_gdf": gdf}
    fig = map_facet(
        [
            {
                "panels": [
                    dict(p, title="hero", title_style={"fontsize": 18}),
                    dict(p, title="small", boundary_style={"linewidth": 0.2}),
                ],
                "extent": SYNTHETIC_EXTENT,
                "cbar": None,
            }
        ],
        fig_width=10,
        boundary_style={"linewidth": 0.8, "color": "red"},
        title_style={"fontsize": 9},
    )
    lw0 = fig.axes_by_name["map:r0c0"].collections[-1].get_linewidths()[0]
    lw1 = fig.axes_by_name["map:r0c1"].collections[-1].get_linewidths()[0]
    assert lw0 == 0.8  # figure-level default
    assert lw1 == 0.2  # panel override wins that key (color stays red from the figure level)
    assert fig.axes_by_name["map:r0c0"].title.get_fontsize() == 18  # panel override
    assert fig.axes_by_name["map:r0c1"].title.get_fontsize() == 9  # figure-level default
    plt.close(fig)


def test_map_facet_bar_style_and_figure_title_style():
    from matplotlib.colors import Normalize

    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.maps import map_facet

    gdf = make_synthetic_continents()
    fig = map_facet(
        [
            {
                "panels": [
                    {"gdf": gdf, "value_col": "value", "cmap": "viridis", "norm": Normalize(0, 100)}
                ],
                "extent": SYNTHETIC_EXTENT,
                "cbar": "shared",
                "bar_style": {"fontsize": 7},  # row override beats figure cbar_fontsize
            }
        ],
        fig_width=10,
        title="Styled band",
        figure_title_style={"fontsize": 30, "fontweight": "bold"},
        cbar_fontsize=11,
        preview=True,
    )
    band_text = fig.axes_by_name["title"].texts[0]
    assert band_text.get_fontsize() == 30
    assert band_text.get_fontweight() == "bold"
    cax = fig.axes_by_name["cbar:r0"].child_axes[0]
    sizes = {t.get_fontsize() for t in cax.get_xticklabels() if t.get_text()}
    assert sizes == {7.0}
    plt.close(fig)


def test_map_facet_unknown_style_key_raises():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.maps import map_facet

    gdf = make_synthetic_continents()
    cmap, norm, _ = binned_colormap([0, 50, 100])
    with pytest.raises(ValueError, match="boundary_style: unknown style keys"):
        map_facet(
            [
                {
                    "panels": [{"gdf": gdf, "value_col": "value", "cmap": cmap, "norm": norm}],
                    "extent": SYNTHETIC_EXTENT,
                    "cbar": None,
                }
            ],
            fig_width=10,
            boundary_style={"lw": 0.8},
        )


def test_map_facet_unknown_cbar_mode_raises():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.maps import map_facet

    gdf = make_synthetic_continents()
    cmap, norm, _ = binned_colormap([0, 50, 100])
    with pytest.raises(ValueError, match="cbar mode"):
        map_facet(
            [
                {
                    "panels": [{"gdf": gdf, "value_col": "value", "cmap": cmap, "norm": norm}],
                    "extent": SYNTHETIC_EXTENT,
                    "cbar": "both",
                }
            ]
        )


def test_world_choropleth_continuous_if_ne_available():
    from idd_figures.lib.examples import exemplar_world_choropleth

    try:
        fig = exemplar_world_choropleth(ocean=False, continuous=True)
    except Exception as e:  # noqa: BLE001 -- network/data availability, not a logic error
        pytest.skip(f"Natural Earth admin0 unavailable: {type(e).__name__}: {e}")
    assert isinstance(fig, Figure)
    plt.close(fig)


def _continents_with_a_missing_value():
    import numpy as np

    from idd_figures.lib.geo_fixture import make_synthetic_continents

    gdf = make_synthetic_continents()
    gdf.loc[0, "value"] = np.nan
    return gdf


def test_map_facet_missing_style_cascades_figure_to_panel():
    from matplotlib.colors import to_rgba

    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT
    from idd_figures.lib.layouts.maps import map_facet

    cmap, norm, _ = binned_colormap([0, 50, 100])
    p = {
        "gdf": _continents_with_a_missing_value(),
        "value_col": "value",
        "cmap": cmap,
        "norm": norm,
    }
    fig = map_facet(
        [
            {
                "panels": [dict(p), dict(p, missing_style={"hatch": "xx"})],
                "extent": SYNTHETIC_EXTENT,
                "cbar": None,
            }
        ],
        fig_width=10,
        missing_style={"color": "lightgrey", "hatch": "///", "edgecolor": "0.4"},
    )
    first = fig.axes_by_name["map:r0c0"].collections[-1]
    second = fig.axes_by_name["map:r0c1"].collections[-1]
    assert first.get_hatch() == "///"  # the figure level
    assert second.get_hatch() == "xx"  # the panel wins that key
    for missing in (first, second):  # the other keys fall through from the figure level
        assert tuple(missing.get_facecolor()[0]) == to_rgba("lightgrey")
        assert tuple(missing.get_edgecolor()[0]) == to_rgba("0.4")
    plt.close(fig)


def test_map_panel_missing_style_reaches_the_map():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT
    from idd_figures.lib.layouts.maps import map_panel

    cmap, norm, colors = binned_colormap([0, 50, 100])
    fig = map_panel(
        extent=SYNTHETIC_EXTENT,
        gdf=_continents_with_a_missing_value(),
        value_col="value",
        cmap=cmap,
        norm=norm,
        colors=colors,
        bin_labels=["low", "high"],
        ocean=False,
        missing_style={"color": "lightgrey", "hatch": "///"},
    )
    assert fig.axes_by_name["map"].collections[-1].get_hatch() == "///"
    plt.close(fig)


def test_map_facet_preview_keeps_the_ocean_fill_and_skips_natural_earth():
    from matplotlib.colors import to_rgba

    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.maps import _preview_ocean, map_facet

    assert _preview_ocean("fill", preview=True) == "fill"
    assert _preview_ocean(ocean=True, preview=True) is False
    assert _preview_ocean(ocean=True, preview=False) is True
    assert _preview_ocean(ocean=False, preview=False) is False

    cmap, norm, _ = binned_colormap([0, 50, 100])
    p = {"gdf": make_synthetic_continents(), "value_col": "value", "cmap": cmap, "norm": norm}
    fig = map_facet(
        [
            {
                "panels": [dict(p, ocean="fill"), dict(p, ocean=True), dict(p)],
                "extent": SYNTHETIC_EXTENT,
                "cbar": None,
            }
        ],
        fig_width=10,
        ocean_style={"color": "#A6B6DC", "alpha": 0.5},
        preview=True,
    )
    filled, natural_earth, none = (fig.axes_by_name[f"map:r0c{j}"] for j in range(3))
    assert filled.get_facecolor() == to_rgba("#A6B6DC", 0.5)
    assert natural_earth.get_facecolor() == none.get_facecolor()  # no fill, and no NE feature
    assert not natural_earth.artists
    plt.close(fig)


def _map_beside_a_plot(**map_options):
    """A general grid: a plain panel on the left, a map cell on the right."""
    from idd_figures.lib.geo_fixture import make_synthetic_continents
    from idd_figures.lib.layouts.grids import cell, grid, paint, panel_grid
    from idd_figures.lib.layouts.maps import map_cell

    cmap, norm, _ = binned_colormap([0, 50, 100])
    polygons = make_synthetic_continents()
    spec = grid(
        (1, 2),
        [
            cell((0, 0), paint(lambda ax, _data: ax.plot([0, 1], [0, 1]), None), name="plot"),
            cell(
                (0, 1),
                map_cell(polygons, "value", cmap=cmap, norm=norm, **map_options),
                name="world",
            ),
        ],
    )
    return panel_grid(spec, figsize=(10, 4)), polygons


def test_map_cell_in_a_general_grid_gets_the_projection_and_the_shape_unasked():
    import cartopy.crs as ccrs
    from cartopy.mpl.geoaxes import GeoAxes

    fig, polygons = _map_beside_a_plot()
    world, plot = fig.axes_by_name["world"], fig.axes_by_name["plot"]
    assert isinstance(world, GeoAxes)
    assert isinstance(world.projection, ccrs.PlateCarree)
    assert not isinstance(plot, GeoAxes)
    assert world.get_aspect() == 1.0  # a degree of longitude as long as one of latitude
    assert world.get_adjustable() == "box"
    x0, y0, x1, y1 = polygons.total_bounds  # no extent given: the polygons' bounds
    assert world.get_extent(ccrs.PlateCarree()) == pytest.approx((x0, x1, y0, y1))
    assert not getattr(fig, "_idd_preview", False)
    fig.canvas.draw()  # the cell is not the map's shape: the map sits inside it, undistorted
    width, height = world.get_position().width * 10, world.get_position().height * 4
    assert height / width == pytest.approx((y1 - y0) / (x1 - x0), rel=1e-6)
    plt.close(fig)


def test_map_cell_preview_skips_the_data_and_marks_the_figure():
    drawn, _ = _map_beside_a_plot()
    preview, _ = _map_beside_a_plot(preview=True, ocean="fill")
    n_drawn = len(drawn.axes_by_name["world"].collections)
    n_preview = len(preview.axes_by_name["world"].collections)
    assert n_drawn > 0
    assert n_preview < n_drawn  # the polygons are not drawn
    assert preview._idd_preview is True  # save_figure names such a figure *_preview (test_io)
    assert preview.axes_by_name["world"].get_aspect() == 1.0
    plt.close(drawn)
    plt.close(preview)


def test_map_cell_takes_its_extent_as_given_or_from_the_boundary_and_needs_one():
    from idd_figures.lib.geo_fixture import make_synthetic_continents
    from idd_figures.lib.layouts.maps import map_cell

    polygons = make_synthetic_continents()
    assert map_cell(polygons, "value", extent=(0, 6, 0, 4)).kwargs["extent"] == (0, 6, 0, 4)
    one = polygons.iloc[:1]
    x0, y0, x1, y1 = one.total_bounds
    framed = map_cell(polygons, "value", boundary_gdf=one)
    assert framed.kwargs["extent"] == pytest.approx((x0, x1, y0, y1))  # the boundary's bounds
    assert map_cell(raster=[[1.0]], raster_extent=[0, 2, 0, 1]).kwargs["extent"] == (0, 2, 0, 1)
    with pytest.raises(ValueError, match="map_cell needs extent"):
        map_cell(raster=[[1.0]])


def test_map_cell_defaults_are_a_map_facet_panels_and_unknown_options_raise():
    from idd_figures.lib.layouts.maps import map_cell

    content = map_cell(extent=(0, 6, 0, 4))
    assert {k: content.kwargs[k] for k in ("ocean", "lakes", "coastlines", "borders")} == {
        "ocean": False,
        "lakes": False,
        "coastlines": False,
        "borders": False,
    }
    assert content.kwargs["draw_data"] is True
    assert content.preview is False
    assert [call.method for call in content.axes] == ["set_extent", "set_aspect"]
    asked = map_cell(extent=(0, 6, 0, 4), preview=True, ocean=True, lakes=True, borders=True)
    assert [asked.kwargs[k] for k in ("ocean", "lakes", "borders", "draw_data")] == [False] * 4
    assert map_cell(extent=(0, 6, 0, 4), preview=True, ocean="fill").kwargs["ocean"] == "fill"
    with pytest.raises(TypeError, match="unknown options \\['draw_data', 'not_an_option'\\]"):
        map_cell(extent=(0, 6, 0, 4), not_an_option=1, draw_data=False)


def test_map_axes_calls_are_the_extent_the_aspect_and_the_fill():
    import cartopy.crs as ccrs
    from matplotlib.colors import to_rgba

    from idd_figures.lib.layouts.grids import AxesCall
    from idd_figures.lib.layouts.maps import map_axes_calls

    extent, aspect = map_axes_calls((0, 6, 0, 4), ocean=False)
    assert isinstance(extent, AxesCall)
    assert (extent.method, extent.args) == ("set_extent", ((0, 6, 0, 4),))
    assert isinstance(extent.kwargs["crs"], ccrs.PlateCarree)
    # a degree of longitude as long as one of latitude, inside the cell's box
    assert (aspect.method, aspect.args, aspect.kwargs) == (
        "set_aspect",
        (1.0,),
        {"adjustable": "box"},
    )
    assert len(map_axes_calls((0, 6, 0, 4))) == 2  # the Natural Earth ocean is a painter's mark
    *_, fill = map_axes_calls((0, 6, 0, 4), ocean="fill")
    assert (fill.method, fill.args) == ("set_facecolor", (to_rgba("#A6B6DC", 0.5),))
    *_, styled = map_axes_calls((0, 6, 0, 4), ocean="fill", ocean_style={"color": "red"})
    assert styled.args == (to_rgba("red", 0.5),)
    with pytest.raises(ValueError, match="ocean_style: unknown style keys"):
        map_axes_calls((0, 6, 0, 4), ocean="fill", ocean_style={"colour": "red"})


def test_a_map_cell_sets_its_extent_and_fill_before_the_painter_runs():
    from matplotlib.colors import to_rgba

    from idd_figures.lib.layouts.grids import cell, grid, panel_grid
    from idd_figures.lib.layouts.maps import map_cell
    from idd_figures.lib.painters import maps as painters

    seen = {}
    original = painters.map_cell_painter

    def watching(ax, _data=None, **kwargs):
        seen["xlim"] = tuple(round(v) for v in ax.get_xlim())
        seen["face"] = ax.get_facecolor()
        return original(ax, _data, **kwargs)

    content = map_cell(extent=(0, 6, 0, 4), ocean="fill", ocean_style={"alpha": 1.0})
    content.painter = watching
    fig = panel_grid(grid((1, 1), [cell((0, 0), content, name="map")]), figsize=(6, 4))
    assert seen["xlim"] == (0, 6)
    assert seen["face"] == to_rgba("#A6B6DC", 1.0)
    ax = fig.axes_by_name["map"]
    assert tuple(round(v) for v in ax.get_ylim()) == (0, 4)
    plt.close(fig)


def _pixels(fig):
    import numpy as np

    fig.canvas.draw()
    return np.asarray(fig.canvas.buffer_rgba()).copy()


def test_a_map_cell_written_out_by_the_caller_is_the_map_cell():
    import cartopy.crs as ccrs
    import numpy as np

    from idd_figures.lib.geo_fixture import make_synthetic_continents
    from idd_figures.lib.layouts.grids import cell, grid, paint, panel_grid
    from idd_figures.lib.layouts.maps import map_axes_calls, map_cell
    from idd_figures.lib.painters.maps import map_cell_painter

    polygons = make_synthetic_continents()
    cmap, norm, _ = binned_colormap([0, 25, 50, 75, 100])
    extent = (0, 6, 0, 4)
    options = {"cmap": cmap, "norm": norm, "boundary_gdf": polygons, "ocean": "fill"}
    short = cell((0, 0), map_cell(polygons, "value", extent=extent, **options), name="map")
    written = cell(
        (0, 0),
        paint(map_cell_painter, None, gdf=polygons, value_col="value", extent=extent, **options),
        name="map",
        projection=ccrs.PlateCarree(),
        axes=map_axes_calls(extent, ocean="fill"),
    )
    figures = [panel_grid(grid((1, 1), [c]), figsize=(6, 3)) for c in (short, written)]
    assert figures[1].axes_by_name["map"].get_aspect() == 1.0  # no painter has changed it
    assert np.array_equal(_pixels(figures[0]), _pixels(figures[1]))
    for fig in figures:
        plt.close(fig)


def test_the_map_layouts_cut_the_disputed_lines_to_the_extent_before_the_painter():
    import geopandas as gpd
    from shapely.geometry import box

    from idd_figures.lib.layouts.maps import map_cell

    lines = gpd.GeoDataFrame(
        geometry=[box(2, 1, 9, 3), box(50, 50, 60, 60)], crs="EPSG:4326"
    )  # one reaches out of the extent, one lies outside it
    content = map_cell(extent=(0, 6, 0, 4), disputed_gdf=lines)
    cut = content.kwargs["disputed_gdf"]
    assert len(cut) == 1
    assert tuple(cut.total_bounds) == (2.0, 1.0, 6.0, 3.0)
    assert len(lines) == 2  # the caller's frame is not changed
    preview = map_cell(extent=(0, 6, 0, 4), disputed_gdf=lines, preview=True)
    assert preview.kwargs["disputed_gdf"] is lines  # not drawn in a preview, so not cut


def _legend_entries():
    from matplotlib.patches import Patch

    return [Patch(facecolor="lightgrey", edgecolor="0.3")], ["Not estimated"]


def test_a_map_panel_takes_further_painter_calls_on_its_axes():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.grids import paint
    from idd_figures.lib.painters.annotations import axes_legend
    from idd_figures.lib.painters.maps import outline_painter

    gdf = make_synthetic_continents()
    cmap, norm, _ = binned_colormap([0, 50, 100])
    handles, labels = _legend_entries()
    look = {"extent": SYNTHETIC_EXTENT, "cmap": cmap, "norm": norm, "ocean": False}
    look.update(gdf=gdf, value_col="value", boundary_gdf=gdf, legend_h=0)
    plain = map_panel(**look)
    more = map_panel(
        **look,
        paints=[
            paint(outline_painter, gdf, color="white", zorder=2.5),
            paint(axes_legend, None, loc="lower left", handles=handles, labels=labels),
        ],
    )
    before, after = plain.axes_by_name["map"], more.axes_by_name["map"]
    assert before.get_legend() is None
    assert [t.get_text() for t in after.get_legend().get_texts()] == ["Not estimated"]
    assert len(after.collections) == len(before.collections) + 1
    # run after the map's own layers, and drawn at the level its painter was given
    assert [c.get_zorder() for c in after.collections] == [2, 3, 2.5]
    assert plain.get_size_inches().tolist() == more.get_size_inches().tolist()
    preview = map_panel(
        **look,
        draw_data=False,
        paints=[paint(axes_legend, None, loc="lower left", handles=handles, labels=labels)],
    )
    assert preview.axes_by_name["map"].get_legend() is not None  # run in a preview too
    assert preview._idd_preview is True
    for fig in (plain, more, preview):
        plt.close(fig)


def test_map_cell_with_paints_is_the_list_a_caller_can_write():
    import numpy as np

    from idd_figures.lib.geo_fixture import make_synthetic_continents
    from idd_figures.lib.layouts.grids import Paint, cell, grid, paint, panel_grid
    from idd_figures.lib.layouts.maps import map_cell
    from idd_figures.lib.painters.annotations import axes_legend
    from idd_figures.lib.painters.maps import map_cell_painter

    polygons = make_synthetic_continents()
    cmap, norm, _ = binned_colormap([0, 25, 50, 75, 100])
    handles, labels = _legend_entries()
    options = {"extent": (0, 6, 0, 4), "cmap": cmap, "norm": norm, "ocean": "fill"}

    def box():
        return paint(axes_legend, None, loc="lower left", handles=handles, labels=labels)

    given = map_cell(polygons, "value", paints=[box()], **options)
    assert [type(item) for item in given] == [Paint, Paint]
    assert given[0].painter is map_cell_painter
    assert isinstance(map_cell(polygons, "value", **options), Paint)  # alone, as before
    written = [map_cell(polygons, "value", **options), box()]
    figures = [
        panel_grid(grid((1, 1), [cell((0, 0), content, name="map")]), figsize=(6, 3))
        for content in (given, written)
    ]
    assert figures[0].axes_by_name["map"].get_legend() is not None
    assert np.array_equal(_pixels(figures[0]), _pixels(figures[1]))
    for fig in figures:
        plt.close(fig)
    with pytest.raises(
        TypeError, match=r"paints is a list of paint\(\.\.\.\) calls; got \['dict'\]"
    ):
        map_cell(polygons, "value", paints=[{"painter": axes_legend}], **options)


def test_map_facet_gives_a_panel_its_paints_and_cascades_a_layers_level():
    from idd_figures.lib.geo_fixture import SYNTHETIC_EXTENT, make_synthetic_continents
    from idd_figures.lib.layouts.grids import paint
    from idd_figures.lib.layouts.maps import map_facet
    from idd_figures.lib.painters.annotations import axes_legend

    gdf = make_synthetic_continents()
    cmap, norm, _ = binned_colormap([0, 50, 100])
    handles, labels = _legend_entries()
    p = {"gdf": gdf, "value_col": "value", "cmap": cmap, "norm": norm}
    p.update(admin1_gdf=gdf, boundary_gdf=gdf)
    box = paint(axes_legend, None, loc="lower left", handles=handles, labels=labels)
    fig = map_facet(
        [
            {
                "panels": [
                    dict(p, paints=[box], panel_letter="a"),
                    dict(p, admin1_style={"zorder": 1}, poly_style={"antialiased": False}),
                ],
                "extent": SYNTHETIC_EXTENT,
                "cbar": None,
            }
        ],
        fig_width=10,
        admin1_style={"zorder": 2.5, "color": "white"},
    )
    first, second = fig.axes_by_name["map:r0c0"], fig.axes_by_name["map:r0c1"]
    assert first.get_legend() is not None
    assert second.get_legend() is None
    # admin 1 outlines, fill, boundary: the figure's level, then the panel's own
    assert [c.get_zorder() for c in first.collections] == [2.5, 2, 3]
    assert [c.get_zorder() for c in second.collections] == [1, 2, 3]
    assert list(first.collections[1].get_antialiased()) == [True]
    assert list(second.collections[1].get_antialiased()) == [False]
    assert [t.get_text() for t in first.texts] == ["a"]
    plt.close(fig)


def test_a_map_cells_letter_is_the_cells_or_the_maps_and_drawn_the_same():
    import numpy as np

    from idd_figures.lib.geo_fixture import make_synthetic_continents
    from idd_figures.lib.layouts.grids import cell, grid, panel_grid
    from idd_figures.lib.layouts.maps import map_cell

    polygons = make_synthetic_continents()
    cmap, norm, _ = binned_colormap([0, 25, 50, 75, 100])
    options = {"extent": (0, 6, 0, 4), "cmap": cmap, "norm": norm, "ocean": "fill"}
    of_the_map = cell((0, 0), map_cell(polygons, "value", panel_letter="A", **options))
    of_the_cell = cell((0, 0), map_cell(polygons, "value", **options), letter="A")
    figures = [panel_grid(grid((1, 1), [c]), figsize=(6, 3)) for c in (of_the_map, of_the_cell)]
    assert np.array_equal(_pixels(figures[0]), _pixels(figures[1]))
    for fig in figures:
        plt.close(fig)
