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
