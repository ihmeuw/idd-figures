"""Interactive trajectories (plotly engine).

:func:`trajectory_explorer` is the interactive form of
:func:`idd_figures.lib.painters.trajectory.trajectory_panel`: one path per group through
points ordered by a column, as a plotly Figure in which the path under the pointer is
drawn again, thicker, in a highlight colour.

plotly is an OPTIONAL dependency (the ``interactive`` extra), imported lazily. There is no
Axes to draw on, so the painter contract does not apply: the function builds the Figure
and returns it. Like a painter it writes nothing; the caller exports the page.

plotly restyles nothing on hover by itself, so the highlight needs a script in the page:
pass :data:`HOVER_SCRIPT` as ``post_script`` to plotly's HTML export
(``fig.write_html(path, post_script=HOVER_SCRIPT)``). Without it the page shows the paths
and their tooltips, and nothing is highlighted.
"""

from __future__ import annotations

from idd_figures.lib.frames import level_order
from idd_figures.lib.style import per_series

__all__ = ["HOVER_SCRIPT", "trajectory_explorer"]

# The figure's last trace is the highlight, empty until the pointer is on a path. The
# script fills it from the hovered trace's own x and y, so one trace is restyled per
# hover and the page holds every coordinate once. plotly replaces {plot_id} with the id
# of the figure's div.
HOVER_SCRIPT = """
var gd = document.getElementById('{plot_id}');
var highlight = gd.data.length - 1;
var shown = null;
gd.on('plotly_hover', function(ev) {
  var k = ev.points[0].curveNumber;
  if (k === highlight || k === shown) return;
  shown = k;
  Plotly.restyle(gd, {x: [gd.data[k].x], y: [gd.data[k].y]}, [highlight]);
});
gd.on('plotly_unhover', function() {
  shown = null;
  Plotly.restyle(gd, {x: [[]], y: [[]]}, [highlight]);
});
"""


def _field(source, fmt):
    """A hover-template field: ``%{source}``, with a d3 format when one is given."""
    return f"%{{{source}}}" if fmt is None else f"%{{{source}:{fmt}}}"


def _hover_template(x, y, order, hover, names, fmt):
    """The tooltip of a point: the path's name, the ``order`` value, x and y, and one entry
    per column of ``hover`` (``customdata`` holds the ``order`` value first, then those
    columns). ``names`` maps each column to the name it is printed under; ``fmt`` is one
    d3 format for x, y and the hover columns, or a dict of formats by column."""
    order_fmt = fmt.get(order) if isinstance(fmt, dict) else None
    lines = [
        "<b>%{fullData.name}</b>",
        f"{names[order]} {_field('customdata[0]', order_fmt)}",
        f"{names[x]} {_field('x', per_series(fmt, x))} · "
        f"{names[y]} {_field('y', per_series(fmt, y))}",
    ]
    extra = " · ".join(
        f"{names[column]} {_field(f'customdata[{position}]', per_series(fmt, column))}"
        for position, column in enumerate(hover, start=1)
    )
    if extra:
        lines.append(extra)
    return "<br>".join(lines) + "<extra></extra>"


def _rounded(df, columns, decimals):
    """``df`` with each of ``columns`` rounded to its ``decimals`` (one number for all of
    them, or a dict by column; a column with none is left as it is)."""
    rounding = {column: per_series(decimals, column) for column in columns}
    return df.round({column: places for column, places in rounding.items() if places is not None})


def trajectory_explorer(
    df,
    *,
    x,
    y,
    order,
    group,
    group_order=None,
    labels=None,
    hover=None,
    x_name=None,
    y_name=None,
    order_name=None,
    fmt=".3f",
    decimals=None,
    color="#bbbbbb",
    highlight="#1f6feb",
    lw=1.0,
    marker_size=5.0,
    alpha=0.5,
    highlight_lw=3.0,
    highlight_marker_size=9.0,
    xlabel=None,
    ylabel=None,
    title=None,
    size=(1150, 750),
    template="simple_white",
):
    """One path per ``group`` through the plane of ``x`` and ``y``; return the plotly Figure.

    ``df`` is tidy: one row per group and ``order`` value. The paths are added in
    ``group_order`` (the groups' first appearance in the rows when None; a group not listed
    gets no path), a later one over an earlier one. A path runs through its group's
    rows in the order of ``order``, as a line with a marker at each row
    (``marker_size=None``: the line only), in ``color`` at opacity ``alpha``. The Figure's
    last trace is the highlight: empty here, and filled in a page exported with
    :data:`HOVER_SCRIPT` with the path under the pointer, in ``highlight``
    (``highlight_lw``, ``highlight_marker_size``).

    The tooltip of a point prints its path's name (``labels`` maps a group to its name; a
    group without one prints its own value), the ``order`` value, x and y, and the columns
    of ``hover`` (a list of columns, or a dict from column to the name it is printed
    under). ``x_name``, ``y_name`` and ``order_name`` are the names the three are printed
    under (the column names when None). ``fmt`` is the d3 format of x, y and the hover
    columns: one string for all of them, or a dict by column in which a column without an
    entry is printed as it is; the ``order`` value is printed as it is unless that dict
    names its column.

    ``decimals`` rounds what is written into the page (x, y and the hover columns: one
    number for all of them, or a dict by column), which is what sets the size of the
    exported file beyond plotly.js itself; None writes the values as they are.

    ``xlabel``, ``ylabel`` and ``title`` are drawn only when given. ``size`` is the
    figure's (width, height) in pixels; None leaves both to the page. ``template`` is the
    plotly template.
    """
    import plotly.graph_objects as go

    hover_names = (
        dict(hover) if isinstance(hover, dict) else {column: column for column in hover or []}
    )
    names = {
        **hover_names,
        x: x if x_name is None else x_name,
        y: y if y_name is None else y_name,
        order: order if order_name is None else order_name,
    }
    hover_template = _hover_template(x, y, order, list(hover_names), names, fmt)
    labels = labels or {}
    line_mode = "lines" if marker_size is None else "lines+markers"

    used = list(dict.fromkeys([group, order, x, y, *hover_names]))
    data = _rounded(df[used].sort_values(order, kind="stable"), [x, y, *hover_names], decimals)
    keys = level_order(df[group], group_order)  # the caller's rows, before the sort by order
    traces = [
        go.Scatter(
            x=rows[x].to_numpy(),
            y=rows[y].to_numpy(),
            mode=line_mode,
            name=str(labels.get(key, key)),
            line={"color": color, "width": lw},
            marker={"size": marker_size, "color": color},
            opacity=alpha,
            customdata=rows[[order, *hover_names]].to_numpy(),
            hovertemplate=hover_template,
            showlegend=False,
        )
        for key, rows in ((key, data[data[group] == key]) for key in keys)
    ]
    traces.append(
        go.Scatter(
            x=[],
            y=[],
            mode=line_mode,
            line={"color": highlight, "width": highlight_lw},
            marker={"size": highlight_marker_size, "color": highlight},
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig = go.Figure(traces)
    fig.update_layout(
        title=title,
        xaxis_title=xlabel,
        yaxis_title=ylabel,
        template=template,
        hovermode="closest",
    )
    if size is not None:
        fig.update_layout(width=size[0], height=size[1])
    return fig
