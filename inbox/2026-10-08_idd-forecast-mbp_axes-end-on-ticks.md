---
from_repo: idd-forecast-mbp
date: 2026-10-08
slug: axes-end-on-ticks
category: feature-request
priority: medium
---

## Summary
Axes should end on a labelled tick by default (running past the last number opt-in), and where an axis starts
should be one easy argument: a small gap before the first label (default) or exactly on it.

## Context
Bobby (2026-10-08), on the malaria forecast figures: an axis must not "go off" past its last number. Either the
data's end is a tick (a year axis stops at 2100) or the axis extends to the next labelled value (a count axis whose
data end just past 900 goes on to 950). The `lines` painter currently calls `ax.margins(x=0.01)`
(`src/idd_figures/lib/painters/lines.py`), which runs past the last tick on both ends.

## Details
Matplotlib's default margins leave the axis ending between ticks, so the last value on the axis is unlabelled.
Start of an axis (Bobby): the default is "a little gap" before the first labelled value (as matplotlib does now),
but it must be easy to start AT that value, e.g. an x axis that begins exactly at 2000 with no space between the
y axis and 2000.

## Suggested fix (optional)
A shared helper applied by every painter/layout by default, with an explicit opt-out. idd-forecast-mbp has a
working version at `src/idd_forecast_mbp/lib/viz/axes.py` (`end_on_ticks`, `end_figure_axes_on_ticks`; tests in
`tests/lib/viz/test_axes.py`): limits set to the MaxNLocator ticks that bracket the data, FixedLocator on those
ticks; y always, x only for year axes so categorical bar axes are untouched; `start="gap"` (default, 2% of the span
before the first label) or `start="at"`.
