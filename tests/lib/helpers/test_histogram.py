"""Unit tests for histogram_bins."""

import numpy as np
import pandas as pd
import pytest

from idd_figures.lib.helpers.histogram import histogram_bins

_DF = pd.DataFrame(
    {
        "v": [0.5, 1.5, 1.6, 2.5, 2.6, 2.7, np.nan, 9.0],
        "w": [1.0, 2.0, 2.0, 1.0, 1.0, np.nan, 5.0, 1.0],
    }
)
_EDGES = [0.0, 1.0, 2.0, 3.0]
_POSITIVE = pd.DataFrame({"v": [1.0, 3.0, 10.0, 30.0, 100.0, 1000.0]})


def test_one_row_per_bin_with_its_edges_and_its_count():
    bins = histogram_bins(_DF, value="v", bins=_EDGES)
    assert list(bins.columns) == ["left", "right", "height"]
    assert bins["left"].tolist() == [0.0, 1.0, 2.0]
    assert bins["right"].tolist() == [1.0, 2.0, 3.0]
    assert bins["height"].tolist() == [1.0, 2.0, 3.0]  # 9.0 is outside the edges, NaN left out
    assert all(dtype == "float64" for dtype in bins.dtypes)


def test_weights_sum_per_bin_and_drop_rows_without_a_weight():
    bins = histogram_bins(_DF, value="v", weights="w", bins=_EDGES)
    assert bins["height"].tolist() == [1.0, 4.0, 2.0]  # the 2.7 row has no weight


def test_density_scales_to_unit_area():
    bins = histogram_bins(_DF, value="v", bins=_EDGES, density=True)
    assert float((bins["height"] * (bins["right"] - bins["left"])).sum()) == pytest.approx(1.0)


def test_a_number_of_bins_spans_the_samples_own_range():
    bins = histogram_bins(_DF, value="v", bins=4)
    assert len(bins) == 4
    assert (bins["left"].iloc[0], bins["right"].iloc[-1]) == (0.5, 9.0)
    assert bins["height"].sum() == 7


def test_the_default_is_thirty_bins():
    assert len(histogram_bins(_DF, value="v")) == 30


def test_an_empty_sample_has_no_rows():
    bins = histogram_bins(pd.DataFrame({"v": [np.nan, np.inf]}), value="v", density=True)
    assert list(bins.columns) == ["left", "right", "height"]
    assert len(bins) == 0


def test_a_number_of_bins_on_a_log_scale_is_even_in_log_space():
    bins = histogram_bins(_POSITIVE, value="v", bins=3, scale="log")
    assert bins["left"].tolist() == pytest.approx([1.0, 10.0, 100.0])
    assert bins["right"].tolist() == pytest.approx([10.0, 100.0, 1000.0])
    assert bins["height"].tolist() == [2.0, 2.0, 2.0]


def test_a_number_of_bins_on_a_linear_scale_is_even_in_the_values():
    bins = histogram_bins(_POSITIVE, value="v", bins=3)
    assert (bins["right"] - bins["left"]).tolist() == pytest.approx([333.0] * 3)


def test_edges_are_used_as_given_on_a_log_scale():
    bins = histogram_bins(_POSITIVE, value="v", bins=[1.0, 50.0, 2000.0], scale="log")
    assert bins["left"].tolist() == [1.0, 50.0]
    assert bins["height"].tolist() == [4.0, 2.0]


def test_a_value_that_is_not_positive_raises_on_a_log_scale():
    sample = pd.DataFrame({"v": [0.0, 1.0, 10.0]})
    with pytest.raises(ValueError, match="not positive"):
        histogram_bins(sample, value="v", bins=3, scale="log")
    # with edges, 0 is simply outside
    assert histogram_bins(sample, value="v", bins=[0.5, 5.0, 50.0], scale="log")[
        "height"
    ].tolist() == [1.0, 1.0]


def test_one_distinct_value_on_a_log_scale_gets_a_decade_of_bins():
    bins = histogram_bins(pd.DataFrame({"v": [10.0, 10.0]}), value="v", bins=2, scale="log")
    assert bins["left"].tolist() == pytest.approx([10**0.5, 10.0])
    assert bins["right"].tolist() == pytest.approx([10.0, 10**1.5])
    assert bins["height"].sum() == 2


def test_another_scale_is_refused_by_name():
    with pytest.raises(ValueError, match="pass the bin edges"):
        histogram_bins(_POSITIVE, value="v", bins=3, scale="symlog")


def test_by_bins_each_group_as_its_own_sample_and_keeps_the_columns():
    df = pd.DataFrame({"g": ["b", "b", "a", "a", "a"], "v": [0.0, 2.0, 10.0, 11.0, 14.0]})
    bins = histogram_bins(df, value="v", bins=2, by="g")
    assert list(bins.columns) == ["g", "left", "right", "height"]
    assert bins["g"].tolist() == ["b", "b", "a", "a"]  # groups where they first appear
    assert bins["left"].tolist() == [0.0, 1.0, 10.0, 12.0]  # each group's own range
    assert bins["height"].tolist() == [1.0, 1.0, 2.0, 1.0]


def test_by_takes_several_columns_and_shared_edges():
    df = pd.DataFrame({"g": ["a", "a", "b"], "h": [1, 2, 1], "v": [0.5, 1.5, 0.5]})
    bins = histogram_bins(df, value="v", bins=[0.0, 1.0, 2.0], by=["g", "h"])
    assert list(bins.columns) == ["g", "h", "left", "right", "height"]
    assert len(bins) == 6
    assert bins["height"].tolist() == [1.0, 0.0, 0.0, 1.0, 1.0, 0.0]
