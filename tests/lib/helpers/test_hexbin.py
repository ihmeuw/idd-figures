"""Unit tests for hexbin_bins."""

import numpy as np
import pandas as pd
import pytest
from matplotlib.figure import Figure

from idd_figures.lib.helpers.hexbin import hexbin_bins

_RNG = np.random.default_rng(0)
_DF = pd.DataFrame(
    {
        "x": np.append(_RNG.normal(size=500), [np.nan, 0.0, np.inf]),
        "y": np.append(_RNG.normal(size=500), [0.0, np.nan, 0.0]),
    }
)
_POSITIVE = pd.DataFrame({"x": 10 ** _RNG.normal(size=400), "y": 10 ** _RNG.normal(size=400)})


def _per_bin(bins):
    return bins.groupby("bin", sort=False)["count"].first()


def test_one_row_per_vertex_with_the_bins_count():
    bins = hexbin_bins(_DF, x="x", y="y", gridsize=10)
    assert list(bins.columns) == ["bin", "x", "y", "count"]
    assert {name: str(kind) for name, kind in bins.dtypes.items()} == {
        "bin": "int64",
        "x": "float64",
        "y": "float64",
        "count": "int64",
    }
    assert (bins.groupby("bin").size() == 6).all()
    assert (bins.groupby("bin")["count"].agg(lambda counts: (counts == counts.iloc[0]).all())).all()
    counts = _per_bin(bins)
    assert counts.sum() == 500  # the three rows with a missing or infinite coordinate are left out
    assert counts.min() >= 1  # mincnt=1: empty bins are left out


def test_the_bins_are_matplotlibs():
    bins = hexbin_bins(_DF, x="x", y="y", gridsize=10)
    finite = _DF[np.isfinite(_DF).all(axis=1)]
    expected = Figure().add_subplot().hexbin(finite["x"], finite["y"], gridsize=10, mincnt=1)
    assert _per_bin(bins).tolist() == expected.get_array().tolist()
    centres = bins.groupby("bin", sort=False)[["x", "y"]].mean().to_numpy()
    assert centres == pytest.approx(np.asarray(expected.get_offsets()))


def test_the_vertex_columns_take_the_input_names():
    frame = _DF.rename(columns={"x": "income", "y": "index"})
    bins = hexbin_bins(frame, x="income", y="index", gridsize=6)
    assert list(bins.columns) == ["bin", "income", "index", "count"]


def test_gridsize_extent_and_mincnt_set_the_bins():
    bins = hexbin_bins(_DF, x="x", y="y", gridsize=(4, 2), extent=(-4, 4, -4, 4), mincnt=20)
    assert _per_bin(bins).min() >= 20
    centres = bins.groupby("bin")["x"].mean()
    assert centres.min() >= -4
    assert centres.max() <= 4


def test_hexagons_are_regular_in_log_space_on_a_log_scale():
    bins = hexbin_bins(_POSITIVE, x="x", y="y", gridsize=8, xscale="log", yscale="log")
    logged = hexbin_bins(np.log10(_POSITIVE), x="x", y="y", gridsize=8)
    assert _per_bin(bins).tolist() == _per_bin(logged).tolist()
    assert np.log10(bins[["x", "y"]].to_numpy()) == pytest.approx(logged[["x", "y"]].to_numpy())
    expected = (
        Figure()
        .add_subplot()
        .hexbin(_POSITIVE["x"], _POSITIVE["y"], gridsize=8, mincnt=1, xscale="log", yscale="log")
    )
    assert _per_bin(bins).tolist() == expected.get_array().tolist()


def test_one_log_axis_is_enough():
    half = _POSITIVE.assign(y=np.log10(_POSITIVE["y"]))
    bins = hexbin_bins(half, x="x", y="y", gridsize=8, xscale="log")
    assert _per_bin(bins).sum() == 400
    assert (bins["x"] > 0).all()
    assert (bins["y"] < 0).any()


def test_a_value_that_is_not_positive_raises_on_a_log_scale():
    with pytest.raises(ValueError, match="not positive"):
        hexbin_bins(_DF, x="x", y="y", xscale="log")


def test_another_scale_raises():
    with pytest.raises(ValueError, match="yscale must be one of"):
        hexbin_bins(_DF, x="x", y="y", yscale="symlog")


def test_by_bins_each_group_and_numbers_the_bins_across_them():
    frame = pd.concat([_POSITIVE.assign(g="a"), (_POSITIVE * 2).assign(g="b")], ignore_index=True)
    bins = hexbin_bins(frame, x="x", y="y", gridsize=5, by="g")
    assert list(bins.columns) == ["g", "bin", "x", "y", "count"]
    assert bins["g"].unique().tolist() == ["a", "b"]
    alone = hexbin_bins(_POSITIVE, x="x", y="y", gridsize=5)
    first = bins[bins["g"] == "a"].drop(columns="g").reset_index(drop=True)
    pd.testing.assert_frame_equal(first, alone)
    assert bins.groupby("bin")["g"].nunique().max() == 1  # no bin number is used by two groups
    assert _per_bin(bins[bins["g"] == "b"]).sum() == 400


def test_an_empty_sample_has_no_rows():
    empty = hexbin_bins(_DF.iloc[:0], x="x", y="y")
    assert list(empty.columns) == ["bin", "x", "y", "count"]
    assert len(empty) == 0
    by = hexbin_bins(_DF.iloc[:0].assign(g=[]), x="x", y="y", by="g")
    assert list(by.columns) == ["g", "bin", "x", "y", "count"]
