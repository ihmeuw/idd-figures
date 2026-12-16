"""Map layouts: assemble painters into a placed figure.

Imports the geo stack (cartopy + the map painters) at top — importing this module
means "I want maps"; the rest of the library never pulls it.

``map_panel`` builds ONE aspect-locked title / map / legend stack as a ``panel_grid``
with a ``projection=PlateCarree`` map cell. Geometry is explicit (no tight_layout):
the figure height follows the extent's geographic aspect, the map cell's aspect is
set EXPLICITLY (never "auto" — .claude/DECISIONS.md 2026-08-02), and a guard raises
when margins/hspace would break the derived box. ``map_facet`` (multi-panel) comes next.
"""

from __future__ import annotations

import inspect

import cartopy.crs as ccrs
from matplotlib.colors import to_rgba

from idd_figures.lib.helpers.maps import clip_to_extent
from idd_figures.lib.layouts.geometry import (
    bounds_extent,
    extent_aspect,
    map_row_height,
    solve_figure,
)
from idd_figures.lib.layouts.grids import (
    Paint,
    axes_call,
    bin_legend_cell,
    cell,
    grid,
    label,
    panel_grid,
)
from idd_figures.lib.painters.maps import OCEAN_ALPHA, OCEAN_COLOR, map_cell_painter
from idd_figures.lib.styles import merge_styles, style_kwargs

# bar_style keys ARE bin_legend_cell arguments (identity map = validation only)
_BAR_STYLE = {
    k: k
    for k in (
        "orientation",
        "edgecolor",
        "edge_lw",
        "fontsize",
        "spacing",
        "margin",
        "bin_bottom",
        "bin_top",
        "label_gap",
        "cbar_label_fontsize",
    )
}

# map-cell concern dicts that cascade figure -> row -> panel (key-level merge)
_CELL_CONCERNS = (
    "ocean_style",
    "backdrop_style",
    "coastline_style",
    "border_style",
    "admin1_style",
    "boundary_style",
    "poly_style",
    "disputed_style",
    "letter_style",
    "missing_style",
)


def _cascade_styles(fig_styles, row, panel):
    """One merged dict per map-cell concern: figure -> row -> panel, panel wins per key."""
    out = {}
    for c in _CELL_CONCERNS:
        merged = merge_styles(fig_styles.get(c), row.get(c), panel.get(c))
        if merged:
            out[c] = merged
    return out


__all__ = ["map_axes_calls", "map_cell", "map_facet", "map_panel"]


def _preview_ocean(ocean, *, preview):
    """A panel's ocean option as drawn: a preview skips the Natural Earth ocean
    (``True``) and keeps the background fill (``"fill"``), which needs no data."""
    if preview and ocean != "fill":
        return False
    return ocean


_FULL_BLEED = {"left": 0.0, "right": 1.0, "top": 1.0, "bottom": 0.0}

# what map_cell decides itself; every other argument of map_cell_painter is its option
_SET_BY_MAP_CELL = (
    "ax",
    "_data",
    "gdf",
    "value_col",
    "extent",
    "ocean",
    "lakes",
    "coastlines",
    "borders",
    "draw_data",
)
_MAP_CELL_OPTIONS = tuple(
    name for name in inspect.signature(map_cell_painter).parameters if name not in _SET_BY_MAP_CELL
)


def map_axes_calls(extent, *, ocean=True, ocean_style=None):
    """What a map cell puts on its GeoAxes before the map painters run.

    A list of ``axes_call`` items: the extent (``[lon_min, lon_max, lat_min,
    lat_max]``, in PlateCarree), the aspect (1 inside the cell's box: a degree
    of longitude as long as a degree of latitude; the map painters leave it as
    set) and, with ``ocean="fill"``, the Axes' face colour (``ocean_style``'s
    ``color`` and ``alpha`` over the painters' ocean colour). ``map_cell`` asks
    its cell for them; a caller who paints ``map_cell_painter`` on a cell of its
    own gives them as the cell's ``axes=``, with ``projection=`` beside it.
    """
    calls = [
        axes_call("set_extent", extent, crs=ccrs.PlateCarree()),
        axes_call("set_aspect", 1.0, adjustable="box"),
    ]
    if ocean == "fill":
        tone = {
            "ocean_color": OCEAN_COLOR,
            "ocean_alpha": OCEAN_ALPHA,
            **style_kwargs(
                ocean_style, {"color": "ocean_color", "alpha": "ocean_alpha"}, "ocean_style"
            ),
        }
        calls.append(axes_call("set_facecolor", to_rgba(tone["ocean_color"], tone["ocean_alpha"])))
    return calls


def _map_content(painter_kwargs, *, projection=None, preview=False, paints=None):
    """A map as the content of a grid cell: ``map_cell_painter`` with what a map asks of
    its cell. The grid makes the Axes with the projection (PlateCarree when None), sets
    the extent, the aspect and an ``ocean="fill"`` background on it before painting
    (:func:`map_axes_calls`) and marks the Figure when ``preview``. A ``disputed_gdf``
    is cut to the extent here (:func:`idd_figures.lib.helpers.maps.clip_to_extent`):
    the painter draws the lines it is given. The one place these are done:
    ``map_cell``, ``map_panel`` and ``map_facet`` all build their map cells here.

    ``paints`` is further ``paint(...)`` calls for the same Axes: the content is then
    the list of the map's call and those, which the cell paints in that order."""
    disputed = painter_kwargs.get("disputed_gdf")
    if disputed is not None and painter_kwargs.get("draw_data", True):
        painter_kwargs = {
            **painter_kwargs,
            "disputed_gdf": clip_to_extent(disputed, painter_kwargs["extent"]),
        }
    further = list(paints or ())
    strangers = [type(item).__name__ for item in further if not isinstance(item, Paint)]
    if strangers:
        msg = f"paints is a list of paint(...) calls; got {strangers}"
        raise TypeError(msg)
    the_map = Paint(
        map_cell_painter,
        None,
        painter_kwargs,
        projection=ccrs.PlateCarree() if projection is None else projection,
        preview=preview,
        axes=map_axes_calls(
            painter_kwargs["extent"],
            ocean=painter_kwargs.get("ocean", True),
            ocean_style=painter_kwargs.get("ocean_style"),
        ),
    )
    return [the_map, *further] if further else the_map


def _default_extent(gdf, options):
    """The extent of a map cell given none: the bounds of the boundary, else of the
    polygons, else the raster's own extent."""
    for frame in (options.get("boundary_gdf"), gdf):
        if frame is not None:
            return bounds_extent(frame)
    if options.get("raster_extent") is not None:
        return tuple(options["raster_extent"])
    msg = "map_cell needs extent=(x0, x1, y0, y1), or a gdf, boundary_gdf or raster_extent to take it from"
    raise ValueError(msg)


def map_cell(
    gdf=None,
    value_col=None,
    *,
    extent=None,
    projection=None,
    preview=False,
    ocean=False,
    lakes=False,
    coastlines=False,
    borders=False,
    paints=None,
    **options,
):
    """A map as the content of a cell of any grid (``grid``, ``inch_grid``, ``banded_grid``).

    ``cell((0, 1), map_cell(gdf, "value", cmap=cmap, norm=norm))`` puts a map beside
    whatever the other cells hold. Nothing else is said for the cell: the grid makes
    its Axes with the map projection (``projection``; PlateCarree when None; a
    ``projection`` on the cell itself wins), ``map_cell_painter`` paints it, and the
    map keeps its shape inside the cell (a degree of longitude as long as a degree of
    latitude, the map centred in a cell of another shape). It is the cell a caller
    can also write out: ``cell(at, paint(map_cell_painter, None, extent=extent, ...),
    projection=ccrs.PlateCarree(), axes=map_axes_calls(extent))``, with a
    ``disputed_gdf`` cut to the extent first (``helpers.maps.clip_to_extent``).

    Pass ``gdf`` + ``value_col`` (choropleth) or ``raster=`` (+ ``raster_extent=``).
    ``extent`` is ``(x0, x1, y0, y1)``; None takes the bounds of ``boundary_gdf``,
    else of ``gdf``, else ``raster_extent``. ``ocean``, ``lakes``, ``coastlines`` and
    ``borders`` are off unless asked for, as in a ``map_facet`` panel. Every other
    option is ``map_cell_painter``'s (``cmap``, ``norm``, ``boundary_gdf``,
    ``missing_color``, the style dicts, ...); an unknown one raises here, not when
    the figure is drawn. The colour bar is a cell of its own (``colorbar`` on the
    same ``norm``).

    ``paints`` is a list of further ``paint(...)`` calls on the map's Axes, run in
    order after the map's own layers: another outline layer
    (``paint(outline_painter, gdf, zorder=2.5)``), a legend inside the map
    (``paint(axes_legend, None, loc="lower left", handles=..., labels=...)``),
    marks at places. Each mark is drawn at the level its painter is given
    (``zorder``), whatever the order of the calls; they are run in a preview
    too. With ``paints`` the content is a list (the map's call, then those),
    which is also what a caller can write: ``cell(at, [map_cell(...),
    paint(...)])``.

    ``preview=True`` is the fast pass for working on a layout: the data and the
    Natural Earth layers are not drawn (an ``ocean="fill"`` background is), and the
    Figure is marked so that ``io.save_figure`` names the file ``*_preview``.
    """
    unknown = sorted(set(options) - set(_MAP_CELL_OPTIONS))
    if unknown:
        msg = f"map_cell got unknown options {unknown}; it takes {sorted(_MAP_CELL_OPTIONS)}"
        raise TypeError(msg)
    return _map_content(
        {
            "extent": _default_extent(gdf, options) if extent is None else extent,
            "gdf": gdf,
            "value_col": value_col,
            "ocean": _preview_ocean(ocean, preview=preview),
            "lakes": not preview and lakes,
            "coastlines": not preview and coastlines,
            "borders": not preview and borders,
            "draw_data": not preview,
            **options,
        },
        projection=projection,
        preview=preview,
        paints=paints,
    )


def _assert_map_box_matches_extent(fig, ax, extent, *, tol=0.01):
    """Raise when the map cell's allocated box aspect diverges from the extent aspect.

    The aspect is explicit (no ``set_aspect("auto")``), so a mismatched box would
    letterbox the map — we fail loudly at build time instead of drawing it wrong.
    """
    fw, fh = fig.get_size_inches()
    pos = ax.get_position(original=True)
    box = (pos.height * fh) / (pos.width * fw)
    want = (extent[3] - extent[2]) / (extent[1] - extent[0])
    if abs(box - want) > tol * want:
        msg = (
            f"map cell box aspect {box:.4f} != extent aspect {want:.4f}: margins/hspace "
            "broke the derived geometry. Use the defaults or aspect-preserving values; "
            "arbitrary margins need the geometry solver (map_facet)."
        )
        raise ValueError(msg)


def map_panel(
    *,
    extent,
    cmap=None,
    norm=None,
    colors=None,
    bin_labels=None,
    gdf=None,
    value_col=None,
    raster=None,
    raster_extent=None,
    base_admin_gdf=None,
    admin1_gdf=None,
    boundary_gdf=None,
    disputed_gdf=None,
    ocean=True,
    lakes=False,
    coastlines=False,
    borders=False,
    masked_color=None,
    masked_alpha=1.0,
    missing_color=None,
    ocean_style=None,
    backdrop_style=None,
    coastline_style=None,
    border_style=None,
    admin1_style=None,
    boundary_style=None,
    poly_style=None,
    disputed_style=None,
    letter_style=None,
    missing_style=None,
    title_style=None,
    subtitle_style=None,
    legend_title_style=None,
    bar_style=None,
    fig_width=12,
    title_h=0.5,
    subtitle_h=0.0,
    legend_h=0.75,
    legend_title_h=0.25,
    legend_title_pos="below",
    margins=None,
    hspace=0.0,
    title=None,
    subtitle=None,
    legend_title=None,
    title_fontsize=22,
    subtitle_fontsize=16,
    legend_title_fontsize=18,
    legend_fontsize=14,
    panel_letter=None,
    panel_letter_fontsize=24,
    use_colorbar=False,
    mappable=None,
    draw_data=True,
    paints=None,
):
    """Assemble a single map figure and return it.

    Provide EITHER ``gdf`` + ``value_col`` (choropleth) OR ``raster`` (+ optional
    ``raster_extent``). ``cmap``/``norm``/``colors``/``bin_labels`` come from
    ``colors.binned_colormap`` + ``bins.map_bin_labels`` (compute once, pass in).
    Rows (top->bottom): title / subtitle / map / legend / legend-title; any row with
    zero height (or no text) is omitted. ``draw_data=False`` renders the full layout
    but skips the expensive map draw (fast layout iteration). Heights are inches;
    the map row's height follows ``fig_width * (lat-span / lon-span)`` so the map is
    undistorted. The caller saves (see ``io.save_figure``).

    ``paints`` is a list of further ``paint(...)`` calls on the map's Axes, run in
    order after the map's own layers (see ``map_cell``): a legend or a "not
    estimated" box inside the map (``paint(axes_legend, None, loc="lower left",
    handles=..., labels=...)``), another outline layer (``paint(outline_painter,
    gdf, zorder=2.5)``).

    Style dicts (same vocabulary/cascade as ``map_facet``, DECISIONS 2026-08-04):
    the map-cell concerns (``ocean_style``, ``backdrop_style``, ``coastline_style``,
    ``border_style``, ``admin1_style``, ``boundary_style``, ``poly_style``,
    ``disputed_style``, ``letter_style``, ``missing_style``) flow to
    ``map_cell_painter``, which lists each one's keys; a layer's ``zorder`` key
    is the level it is drawn at (``admin1_style={"zorder": 2.5}``: the admin 1
    outlines over the fill and under the boundary);
    ``title_style``/``subtitle_style``/``legend_title_style`` are text kwargs that
    win over the matching ``*_fontsize``; ``bar_style`` carries any
    ``bin_legend_cell`` knob and wins over ``legend_fontsize``."""
    aspect = (extent[3] - extent[2]) / (extent[1] - extent[0])
    map_h = fig_width * aspect

    map_content = _map_content(
        {
            "extent": extent,
            "gdf": gdf,
            "value_col": value_col,
            "raster": raster,
            "raster_extent": raster_extent,
            "cmap": cmap,
            "norm": norm,
            "base_admin_gdf": base_admin_gdf,
            "admin1_gdf": admin1_gdf,
            "boundary_gdf": boundary_gdf,
            "disputed_gdf": disputed_gdf,
            "ocean": ocean,
            "lakes": lakes,
            "coastlines": coastlines,
            "borders": borders,
            "masked_color": masked_color,
            "masked_alpha": masked_alpha,
            "missing_color": missing_color,
            "draw_data": draw_data,
            "panel_letter": panel_letter,
            "panel_letter_fontsize": panel_letter_fontsize,
            "ocean_style": ocean_style,
            "backdrop_style": backdrop_style,
            "coastline_style": coastline_style,
            "border_style": border_style,
            "admin1_style": admin1_style,
            "boundary_style": boundary_style,
            "poly_style": poly_style,
            "disputed_style": disputed_style,
            "letter_style": letter_style,
            "missing_style": missing_style,
        },
        preview=not draw_data,
        paints=paints,
    )

    have_legend = colors is not None or mappable is not None
    legend_content = None
    if have_legend and legend_h > 0:
        legend_content = bin_legend_cell(
            colors=colors,
            labels=bin_labels,
            mappable=mappable,
            use_colorbar=use_colorbar,
            **{"fontsize": legend_fontsize, **style_kwargs(bar_style, _BAR_STYLE, "bar_style")},
        )
    rows = []
    if title and title_h > 0:
        kw = {"fontsize": title_fontsize, **(title_style or {})}
        rows.append({"h": title_h, "content": label(title, **kw)})
    if subtitle and subtitle_h > 0:
        kw = {"fontsize": subtitle_fontsize, **(subtitle_style or {})}
        rows.append({"h": subtitle_h, "content": label(subtitle, **kw)})
    rows.append({"h": map_h, "content": map_content, "name": "map"})
    legend_cell = None if legend_content is None else {"h": legend_h, "content": legend_content}
    title_cell = (
        {
            "h": legend_title_h,
            "content": label(
                legend_title, **{"fontsize": legend_title_fontsize, **(legend_title_style or {})}
            ),
        }
        if legend_title and legend_title_h > 0
        else None
    )
    order = [title_cell, legend_cell] if legend_title_pos == "above" else [legend_cell, title_cell]
    rows.extend(r for r in order if r is not None)

    fig_h = sum(r["h"] for r in rows)
    cells = [cell((i, 0), r["content"], name=r.get("name")) for i, r in enumerate(rows)]
    spec = grid(
        (len(rows), 1),
        cells,
        height_ratios=[r["h"] / fig_h for r in rows],
        margins=margins or _FULL_BLEED,
        wspace=0.0,
        hspace=hspace,
    )
    fig = panel_grid(spec, figsize=(fig_width, fig_h))
    # the grid has set the map cell's extent, aspect and preview mark (_map_content)
    _assert_map_box_matches_extent(fig, fig.axes_by_name["map"], extent)
    return fig


def _panel_mappable(panel):
    """Build the colorbar mappable from the panel's declared cmap/norm.

    NEVER harvested from drawn artists (``ax.collections[0]`` is the fragile
    pattern the lsae survey flagged) — bars work identically in preview mode.
    """
    from matplotlib.cm import ScalarMappable

    sm = ScalarMappable(norm=panel["norm"], cmap=panel["cmap"])
    sm.set_array([])
    return sm


def _is_per_panel(value):
    """True when a cbar_ticks/cbar_tick_labels entry is one-per-panel: a list whose entries
    are each a list (that panel's ticks) or None (no pinned ticks for that panel).

    Checked over every entry, not just the first: a row whose first bars pin nothing
    and whose last does (``[None, None, [1, 10, 100]]``) is per-panel too.
    """
    return (
        isinstance(value, (list, tuple))
        and bool(value)
        and all(v is None or isinstance(v, (list, tuple)) for v in value)
        and any(isinstance(v, (list, tuple)) for v in value)
    )


def _per_panel_bar_arg(value, k, what):
    """Broadcast a row-level cbar_ticks/cbar_tick_labels entry to one per panel.

    A flat list applies to every bar in the row; a list-of-lists is per panel —
    mirroring ``cbar_label``'s str-or-list semantics — so a mode="each" row whose
    panels carry different scales can pin different ticks on each bar.
    """
    if value is None:
        return [None] * k
    if _is_per_panel(value):
        if len(value) != k:
            msg = f"{what}: {len(value)} per-panel entries for {k} panels"
            raise ValueError(msg)
        return list(value)
    return [value] * k


def _bar_cell(row, panels, out_i, i, wspace, cbar_fontsize, fig_bar_style):
    """The colorbar cell for one map row: one spanning cell ("shared") or a 1xk
    grid of per-panel cells ("each"). ``bar_style`` cascades figure -> row ->
    panel ("each" only); per-panel cbar_ticks/cbar_tick_labels are "each" only."""
    mode = row["cbar"]
    k = len(panels)
    labels = row.get("cbar_label")
    band = row.get("cbar_band")  # (bin_bottom, bin_top) of the ramp within its cell
    ticks = row.get("cbar_ticks")  # declared tick positions for continuous bars
    tick_labels = row.get("cbar_tick_labels")
    row_bar_style = merge_styles(fig_bar_style, row.get("bar_style"))
    if mode == "shared":
        if _is_per_panel(ticks) or _is_per_panel(tick_labels):
            msg = 'per-panel cbar_ticks/cbar_tick_labels need cbar mode "each" (one bar per panel)'
            raise ValueError(msg)
        return cell(
            (out_i, 0),
            _bar_content(
                panels[0],
                labels,
                cbar_fontsize,
                band=band,
                ticks=ticks,
                tick_labels=tick_labels,
                style=row_bar_style,
            ),
            name=f"cbar:r{i}",
        )
    if mode == "each":
        per = labels if isinstance(labels, (list, tuple)) else [labels] * k
        per_ticks = _per_panel_bar_arg(ticks, k, "cbar_ticks")
        per_tick_labels = _per_panel_bar_arg(tick_labels, k, "cbar_tick_labels")
        bar_row = grid(
            (1, k),
            [
                cell(
                    (0, j),
                    _bar_content(
                        p,
                        per[j],
                        cbar_fontsize,
                        band=band,
                        ticks=per_ticks[j],
                        tick_labels=per_tick_labels[j],
                        style=merge_styles(row_bar_style, p.get("bar_style")),
                    ),
                    name=f"cbar:r{i}c{j}",
                )
                for j, p in enumerate(panels)
            ],
            wspace=wspace,
        )
        return cell((out_i, 0), bar_row)
    msg = f"unknown cbar mode {mode!r}: use 'shared', 'each', or None"
    raise ValueError(msg)


def _facet_geometry(heights, *, panel_title_h, bottom_pad_h, margins_lr, has_title):
    """Outer-grid geometry for ``map_facet``: figure height, margins, hspace, ratios.

    Every inter-row gap is exactly the ``panel_title_h`` allowance. Without a
    title band the top margin reserves that same allowance for the first row's
    panel titles; WITH one, the gap below the band already provides it, so the
    top margin reserves nothing and the figure grows by exactly the band height.
    """
    n = len(heights)
    content = sum(heights)
    hspace = 0.0 if n == 1 else panel_title_h / (content / n)
    top_allow_h = 0.0 if has_title else panel_title_h
    fig_h = content + (n - 1) * panel_title_h + top_allow_h + bottom_pad_h
    margins = {**margins_lr, "top": 1 - top_allow_h / fig_h, "bottom": bottom_pad_h / fig_h}
    _, ratios = solve_figure(heights, margins=margins, hspace=hspace)
    return fig_h, margins, hspace, ratios


# ramp band inside a bar cell: high enough that ticks + label fit BELOW it,
# inside the same cell — a bar's ink never leaks into the inter-row gap
_BAR_BAND = {"bin_bottom": 0.55, "bin_top": 0.95}


def _bar_content(panel, bar_label, fontsize, band=None, ticks=None, tick_labels=None, style=None):
    """Grid content for one colorbar/legend cell: discrete swatches if the panel
    declares ``colors`` (the house default), else a continuous bar from cmap/norm.

    ``band`` overrides the ramp's (bin_bottom, bin_top) within the cell — the
    knob for "the bar is too thick/thin" without touching the cell's height.
    ``ticks``/``tick_labels`` pin the continuous bar's tick positions (data
    units) and their labels — DECLARED values only, e.g. natural-unit ticks on
    a log norm; they have no meaning for discrete rows (``bin_labels`` there).
    ``style`` is the cascaded ``bar_style``: any ``bin_legend_cell`` knob
    (edge_lw, spacing, label_gap, fontsize, bin_bottom/bin_top, ...) — it wins
    over ``band`` and over the figure-wide ``cbar_fontsize``."""
    kw = dict(_BAR_BAND) if band is None else {"bin_bottom": band[0], "bin_top": band[1]}
    kw["fontsize"] = fontsize
    kw.update(style_kwargs(style, _BAR_STYLE, "bar_style"))
    if panel.get("colors") is not None:
        if ticks is not None or tick_labels is not None:
            msg = (
                "cbar_ticks/cbar_tick_labels apply to continuous bars; discrete rows use bin_labels"
            )
            raise ValueError(msg)
        return bin_legend_cell(colors=panel["colors"], labels=panel.get("bin_labels"), **kw)
    if tick_labels is not None and ticks is None:
        msg = "cbar_tick_labels requires cbar_ticks (labels relabel exactly those positions)"
        raise ValueError(msg)
    return bin_legend_cell(
        mappable=_panel_mappable(panel),
        use_colorbar=True,
        cbar_label=bar_label,
        ticks=ticks,
        labels=tick_labels,
        **kw,
    )


def map_facet(
    rows,
    *,
    fig_width=16.0,
    projection=None,
    wspace=0.02,
    title=None,
    title_h=0.6,
    title_fontsize=22,
    figure_title_style=None,
    title_style=None,
    panel_title_h=0.4,
    cbar_h=0.85,
    bottom_pad_h=0.15,
    side_margins=(0.02, 0.98),
    cbar_fontsize=11,
    bar_style=None,
    ocean_style=None,
    backdrop_style=None,
    coastline_style=None,
    border_style=None,
    admin1_style=None,
    boundary_style=None,
    poly_style=None,
    disputed_style=None,
    letter_style=None,
    missing_style=None,
    preview=False,
):
    """Multi-panel map figure: rows of fixed-aspect map panels + group colorbar rows.

    ``rows`` is a list of dicts::

        {"panels": [{"gdf": ..., "value_col": ...,        # or "raster": ...
                     "cmap": ..., "norm": ...,             # or "vmin"/"vmax"
                     "colors": ..., "bin_labels": ...,     # optional: discrete legend
                     "title": ..., "name": ...,
                     "ocean": bool | "fill",               # NE ocean, or a background fill
                     "lakes"/"coastlines"/"borders": bool, # NE features (skipped in preview)
                     "masked_color": ..., "disputed_gdf": ..., "admin1_gdf": ...,
                     "panel_letter": ...,
                     "paints": [paint(...), ...],          # further painter calls (map_cell)
                     "<concern>_style": {...}}, ...],       # any cascading style dict (below)
         "extent": (x0, x1, y0, y1),                       # per row
         "cbar": "shared" | "each" | None,
         "cbar_label": str | list[str],
         "cbar_h": inches,                                  # optional per-row cell height
         "cbar_band": (bin_bottom, bin_top),                # optional ramp thickness in the cell
         "cbar_ticks": [values] | [[values], ...],          # optional: pin continuous-bar ticks
         "cbar_tick_labels": [str] | [[str], ...],          # optional: relabel exactly those ticks
         "bar_style": {...}, "<concern>_style": {...}}      # row-level style overrides

    STYLE CASCADE (house ruling, DECISIONS 2026-08-04): every drawn style is
    reachable through a concern-specific dict settable at figure level (kwargs
    below), row level, and panel level; merging is KEY-LEVEL, panel wins, and
    unset keys fall through to the painter defaults. Map-cell concerns:
    ``ocean_style`` {color, alpha}, ``backdrop_style`` {color, alpha,
    edgecolor, linewidth, zorder}, ``coastline_style``/``border_style``/
    ``admin1_style``/``boundary_style``/``disputed_style`` {color, linewidth,
    linestyle, alpha, zorder}, ``poly_style`` {edgecolor, linewidth, zorder,
    antialiased}, ``missing_style`` {color, hatch, edgecolor, linewidth}
    (polygons without a value; its ``color`` wins over a panel's
    ``missing_color``), ``letter_style`` (text kwargs + x/y). A ``zorder`` key
    is the level its layer is drawn at (``painters.maps`` lists the levels a
    map has without one): ``admin1_style={"zorder": 2.5}`` puts the admin 1
    outlines over the fill and under the boundary. ``title_style`` styles
    PANEL titles (any ``set_title`` kwarg: fontsize, fontweight, pad, ...);
    ``figure_title_style`` styles the figure title band (text kwargs, wins
    over ``title_fontsize``); ``bar_style`` carries any ``bin_legend_cell``
    knob (edge_lw, spacing, label_gap, fontsize, bin_bottom/bin_top, ...) and
    cascades figure -> row -> panel ("each" mode). Unknown style keys raise.

    Everything is derived (``lib.layouts.geometry``): panel widths charge
    ``wspace`` against the mean panel, row heights follow the extent aspect in
    projected units, and inter-row gaps are an EXPLICIT title allowance
    (``panel_title_h`` inches — titles never survive on accidental slack).
    ``title`` adds a figure-level title band as its OWN spanning grid cell
    (``title_h`` inches; no title, no row — the figure grows by exactly
    ``title_h``), never a ``suptitle`` floating on margin slack.
    Colorbars/legends are grid CELLS spanning the panels they serve; their
    drawn size inside the cell is the legend painter's inset knobs; a "shared"
    bar uses the FIRST panel's colour declaration; ``cbar_ticks`` /
    ``cbar_tick_labels`` pin a continuous bar's tick positions/labels (declared
    values only — e.g. natural-unit ticks on a log ramp); a list-of-lists is
    per panel (mode "each" only), for rows whose bars carry different scales.
    Map cells get explicit
    aspect (never "auto") and the box guard raises on mismatch. ``preview=True``
    skips data draws and Natural Earth features (``ocean="fill"`` is a
    background colour, not Natural Earth, and is kept) and marks the figure so
    ``io.save_figure`` suffixes ``_preview``. Named axes come back via
    ``fig.axes_by_name`` (defaults ``map:r{i}c{j}`` / ``cbar:r{i}[c{j}]``;
    the title band is ``"title"``).
    """
    proj = projection or ccrs.PlateCarree()
    margins_lr = {"left": side_margins[0], "right": side_margins[1]}
    fig_styles = {
        "ocean_style": ocean_style,
        "backdrop_style": backdrop_style,
        "coastline_style": coastline_style,
        "border_style": border_style,
        "admin1_style": admin1_style,
        "boundary_style": boundary_style,
        "poly_style": poly_style,
        "disputed_style": disputed_style,
        "letter_style": letter_style,
        "missing_style": missing_style,
    }

    outer_cells, heights, map_names = [], [], []
    out_i = 0
    if title:
        band_kw = {"fontsize": title_fontsize, **(figure_title_style or {})}
        outer_cells.append(cell((0, 0), label(title, **band_kw), name="title"))
        heights.append(title_h)
        out_i = 1
    for i, row in enumerate(rows):
        panels, extent = row["panels"], row["extent"]
        k = len(panels)
        for p in panels:
            if p.get("norm") is None and p.get("cmap") is not None:
                from matplotlib.colors import Normalize

                p["norm"] = Normalize(p["vmin"], p["vmax"])
        inner = grid(
            (1, k),
            [
                cell(
                    (0, j),
                    map_cell(
                        p.get("gdf"),
                        p.get("value_col"),
                        extent=extent,
                        projection=proj,
                        preview=preview,
                        ocean=p.get("ocean", False),
                        lakes=p.get("lakes", False),
                        coastlines=p.get("coastlines", False),
                        borders=p.get("borders", False),
                        raster=p.get("raster"),
                        raster_extent=p.get("raster_extent"),
                        cmap=p.get("cmap"),
                        norm=p.get("norm"),
                        base_admin_gdf=p.get("base_admin_gdf"),
                        admin1_gdf=p.get("admin1_gdf"),
                        boundary_gdf=p.get("boundary_gdf"),
                        disputed_gdf=p.get("disputed_gdf"),
                        missing_color=p.get("missing_color"),
                        masked_color=p.get("masked_color"),
                        panel_letter=p.get("panel_letter"),
                        paints=p.get("paints"),
                        **_cascade_styles(fig_styles, row, p),
                    ),
                    title=p.get("title"),
                    title_kwargs=merge_styles(
                        title_style, row.get("title_style"), p.get("title_style")
                    )
                    or None,
                    name=p.get("name") or f"map:r{i}c{j}",
                )
                for j, p in enumerate(panels)
            ],
            wspace=wspace,
        )
        map_names.append(([p.get("name") or f"map:r{i}c{j}" for j, p in enumerate(panels)], extent))
        outer_cells.append(cell((out_i, 0), inner))
        heights.append(
            map_row_height(
                fig_width, margins=margins_lr, ncols=k, aspect=extent_aspect(extent), wspace=wspace
            )
        )
        out_i += 1

        if row.get("cbar") is None:
            continue
        outer_cells.append(_bar_cell(row, panels, out_i, i, wspace, cbar_fontsize, bar_style))
        heights.append(row.get("cbar_h", cbar_h))
        out_i += 1

    fig_h, margins, hspace, ratios = _facet_geometry(
        heights,
        panel_title_h=panel_title_h,
        bottom_pad_h=bottom_pad_h,
        margins_lr=margins_lr,
        has_title=bool(title),
    )
    spec = grid(
        (len(heights), 1), outer_cells, height_ratios=ratios, margins=margins, hspace=hspace
    )
    fig = panel_grid(spec, figsize=(fig_width, fig_h))
    # the grid has set each map cell's extent, aspect and preview mark (_map_content)
    for names, extent in map_names:
        for nm in names:
            _assert_map_box_matches_extent(fig, fig.axes_by_name[nm], extent)
    return fig
