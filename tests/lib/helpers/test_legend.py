"""Unit tests for the bin-legend helper: where the swatches and labels go."""

import numpy as np
import pytest

from idd_figures.lib.helpers.legend import bin_swatches


def test_the_swatches_are_equal_rectangles_in_one_centred_row():
    rows = bin_swatches(["a", "b", "c", "d"], margin=0.05, spacing=0.01)
    assert list(rows.columns) == [
        "left", "bottom", "width", "height", "color", "label", "label_x", "label_y",
    ]  # fmt: skip
    width = (1 - 2 * 0.05 - 3 * 0.01) / 4
    assert np.allclose(rows["width"], width)
    assert np.allclose(np.diff(rows["left"]), width + 0.01)  # spacing between two swatches
    assert rows["left"].iloc[0] == pytest.approx(0.05)  # the margin at each side
    assert rows["left"].iloc[-1] + width == pytest.approx(0.95)
    centre = (rows["left"] + rows["width"] / 2).mean()
    assert centre == pytest.approx(0.5)
    assert list(rows["color"]) == ["a", "b", "c", "d"]


def test_the_band_and_the_labels_follow_their_fractions():
    rows = bin_swatches(["a", "b"], ["low", "high"], bin_bottom=0.3, bin_top=0.9, label_gap=0.1)
    assert np.allclose(rows["bottom"], 0.3)
    assert np.allclose(rows["height"], 0.6)
    assert list(rows["label"]) == ["low", "high"]
    assert np.allclose(rows["label_x"], rows["left"] + rows["width"] / 2)  # centred under it
    assert np.allclose(rows["label_y"], 0.2)  # label_gap under the swatch


def test_without_labels_the_label_column_is_empty():
    rows = bin_swatches(["a", "b", "c"])
    assert rows["label"].isna().all()


def test_a_color_given_as_a_tuple_or_an_array_is_kept_whole():
    colors = [(1.0, 0.0, 0.0, 1.0), np.array([0.0, 1.0, 0.0, 1.0])]
    rows = bin_swatches(colors)
    assert rows["color"].iloc[0] == (1.0, 0.0, 0.0, 1.0)
    assert np.array_equal(rows["color"].iloc[1], [0.0, 1.0, 0.0, 1.0])


def test_one_label_per_color_or_it_raises():
    with pytest.raises(ValueError, match="3 colors and 2 labels"):
        bin_swatches(["a", "b", "c"], ["x", "y"])


def test_no_colors_is_a_frame_without_rows():
    rows = bin_swatches([])
    assert len(rows) == 0
    assert "left" in rows.columns
