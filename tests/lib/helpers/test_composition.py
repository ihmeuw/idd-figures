"""Unit tests for the composition helpers: shares on one sum, arrow steps, the Axes' plane."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from idd_figures.lib.helpers.composition import arrow_steps, scale_shares, ternary_xy

_DF = pd.DataFrame(
    {
        "t0": [6.0, 0.2],
        "l0": [2.0, 0.5],
        "r0": [2.0, 0.3],
        "t1": [3.0, 1.0],
        "l1": [3.0, 2.0],
        "r1": [4.0, 7.0],
        "name": ["a", "b"],
    }
)
_START, _END = ("t0", "l0", "r0"), ("t1", "l1", "r1")


def test_each_triple_is_scaled_to_sum_to_one():
    scaled = scale_shares(_DF, _START, _END)
    assert np.allclose(scaled[list(_START)].sum(axis=1), 1.0)
    assert np.allclose(scaled[list(_END)].sum(axis=1), 1.0)
    assert scaled.loc[0, list(_START)].tolist() == pytest.approx([0.6, 0.2, 0.2])
    assert scaled.loc[1, list(_END)].tolist() == pytest.approx([0.1, 0.2, 0.7])


def test_only_the_named_columns_change_and_the_input_is_left_alone():
    before = _DF.copy()
    scaled = scale_shares(_DF, _START)
    assert scaled[list(_END)].equals(_DF[list(_END)])  # a triple not named is as it was
    assert list(scaled["name"]) == ["a", "b"]
    assert list(scaled.index) == list(_DF.index)
    assert _DF.equals(before)


def test_total_is_the_sum_the_triples_are_put_on():
    percent = scale_shares(_DF, _START, total=100.0)
    assert np.allclose(percent[list(_START)].sum(axis=1), 100.0)
    assert percent.loc[0, "t0"] == pytest.approx(60.0)


def test_arrow_steps_scale_both_ends_and_add_the_step_from_tail_to_head():
    before = _DF.copy()
    arrows = arrow_steps(_DF, _START, _END)
    assert arrows.loc[0, list(_START)].tolist() == pytest.approx([0.6, 0.2, 0.2])
    assert arrows.loc[0, list(_END)].tolist() == pytest.approx([0.3, 0.3, 0.4])
    steps = arrows[["step_top", "step_left", "step_right"]].to_numpy()
    assert steps[0].tolist() == pytest.approx([-0.3, 0.1, 0.2])  # the head less the tail
    assert steps[1].tolist() == pytest.approx([-0.1, -0.3, 0.4])
    assert np.allclose(steps.sum(axis=1), 0.0)  # both ends are on the same sum
    assert list(arrows["name"]) == ["a", "b"]
    assert _DF.equals(before)  # a copy


def test_arrow_steps_follow_the_total_and_name_their_columns_as_asked():
    arrows = arrow_steps(_DF, _START, _END, total=100.0, step=("dt", "dl", "dr"))
    assert np.allclose(arrows[list(_START)].sum(axis=1), 100.0)
    assert arrows.loc[0, ["dt", "dl", "dr"]].tolist() == pytest.approx([-30.0, 10.0, 20.0])
    assert "step_top" not in arrows.columns


def test_ternary_xy_is_where_the_axes_puts_the_points():
    pytest.importorskip("mpltern")
    fig = plt.figure(figsize=(4, 4))
    tax = fig.add_subplot(projection="ternary")
    placed = ternary_xy(tax, _DF, components=_START)
    marks = tax.scatter(_DF["t0"], _DF["l0"], _DF["r0"])
    fig.canvas.draw()
    # the Axes places a point by its shares of the row's sum; so does its projection
    shares = scale_shares(_DF, _START)
    expected = tax.transProjection.transform(shares[list(_START)].to_numpy())
    assert np.allclose(placed[["x", "y"]].to_numpy(), expected)
    assert np.allclose(np.asarray(marks.get_offsets()), expected)
    assert list(placed["name"]) == ["a", "b"]  # the other columns come along
    assert "x" not in _DF.columns  # a copy
    plt.close(fig)


def test_ternary_xy_names_its_two_columns_as_asked():
    pytest.importorskip("mpltern")
    fig = plt.figure(figsize=(4, 4))
    tax = fig.add_subplot(projection="ternary")
    placed = ternary_xy(tax, _DF, components=_START, x="px", y="py")
    assert {"px", "py"} <= set(placed.columns)
    assert "x" not in placed.columns
    plt.close(fig)
