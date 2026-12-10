"""Unit tests for the map helper: geometries cut to a map's extent."""

import pytest

pytest.importorskip("geopandas")

import geopandas as gpd
from shapely.geometry import LineString, box

from idd_figures.lib.helpers.maps import clip_to_extent


def test_geometries_are_cut_to_the_extents_box():
    gdf = gpd.GeoDataFrame(
        {"name": ["crossing", "outside", "inside"]},
        geometry=[box(2, 1, 9, 3), box(50, 50, 60, 60), LineString([(1, 1), (2, 2)])],
        crs="EPSG:4326",
    )
    cut = clip_to_extent(gdf, [0, 6, 0, 4])  # [lon_min, lon_max, lat_min, lat_max]
    assert sorted(cut["name"]) == ["crossing", "inside"]  # what lies outside is gone
    crossing = cut[cut["name"] == "crossing"].geometry.iloc[0]
    assert crossing.bounds == (2.0, 1.0, 6.0, 3.0)
    assert len(gdf) == 3  # the input is left alone
    assert gdf.geometry.iloc[0].bounds == (2.0, 1.0, 9.0, 3.0)


def test_nothing_inside_is_an_empty_frame():
    gdf = gpd.GeoDataFrame(geometry=[box(50, 50, 60, 60)], crs="EPSG:4326")
    assert len(clip_to_extent(gdf, (0, 6, 0, 4))) == 0
