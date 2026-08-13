"""Seaborn-like declarative plotting API."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any

import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.collections import LineCollection
from matplotlib.transforms import Bbox

from .artists import NodeArtists, TimelinePlot
from .content import ContentLike, TextContent, coerce_content
from .layout import Placement, compute_layout, measure_node
from .model import Layout, Node
from .theme import PAPER, Theme, plotting_context


def _records(data) -> list[Any]:
    if data is None:
        return []
    if hasattr(data, "to_dict"):
        return list(data.to_dict(orient="records"))
    if isinstance(data, Mapping):
        keys = list(data)
        lengths = {len(data[key]) for key in keys}
        if len(lengths) != 1:
            raise ValueError("Column-oriented data values must have equal length")
        return [{key: data[key][index] for key in keys} for index in range(next(iter(lengths), 0))]
    return list(data)


def _value(spec, record, default=None):
    if spec is None:
        return default
    if callable(spec):
        return spec(record)
    if isinstance(spec, str) and isinstance(record, Mapping) and spec in record:
        return record[spec]
    if isinstance(spec, str) and hasattr(record, spec):
        return getattr(record, spec)
    return spec


def _nodes_from_data(data, *, x, title, content, hue, side, lean, width, height, fit, leader_mode) -> list[Node]:
    if x is None:
        raise TypeError("x is required when data is provided")
    result = []
    for index, record in enumerate(_records(data)):
        result.append(
            Node(
                id=str(index),
                x=_value(x, record),
                title=_value(title, record),
                content=_value(content, record),
                category=_value(hue, record),
                side=_value(side, record, "top"),
                lean=_value(lean, record, "right"),
                width=_value(width, record),
                height=_value(height, record),
                fit=_value(fit, record, "contain"),
                leader_mode=_value(leader_mode, record, "auto"),
                metadata=record if isinstance(record, Mapping) else {},
            )
        )
    return result


def _draw_node(ax, placement: Placement, theme: Theme) -> NodeArtists:
    measured = placement.measured
    node = measured.node
    color = theme.color_for(node.category)
    leader_style = {
        "color": theme.muted,
        "linewidth": theme.line_width,
        "solid_capstyle": "round",
        "solid_joinstyle": "round",
        "zorder": 2,
        **node.leader_style,
    }
    rect = placement.rect
    inner = Bbox.from_extents(
        rect.x0 + measured.padding_x_px,
        rect.y0 + measured.padding_y_px,
        rect.x1 - measured.padding_x_px,
        rect.y1 - measured.padding_y_px,
    )
    side_top = node.side == "top"
    if side_top:
        content_bbox = Bbox.from_bounds(inner.x0, inner.y1 - measured.content_height_px, inner.width, measured.content_height_px)
        title_bbox = Bbox.from_extents(inner.x0, inner.y0, inner.x1, content_bbox.y0 - measured.gap_px)
    else:
        content_bbox = Bbox.from_bounds(inner.x0, inner.y0, inner.width, measured.content_height_px)
        title_bbox = Bbox.from_extents(inner.x0, content_bbox.y1 + measured.gap_px, inner.x1, inner.y1)

    content_bboxes: list[Bbox] = []
    if measured.leader_mode == "fanout":
        segments = [
            [placement.anchor, elbow, connection]
            for elbow, connection in zip(placement.elbows or [], placement.connections or [])
        ]
        collection_style = dict(leader_style)
        collection_style.pop("solid_capstyle", None)
        collection_style.pop("solid_joinstyle", None)
        leader = LineCollection(segments, transform=ax.figure.dpi_scale_trans, clip_on=False, **collection_style)
        ax.add_collection(leader)
    elif measured.leader_mode == "aggregate" and measured.content is not None:
        edge = "left" if placement.connection[0] == rect.x0 else "right"
        if not hasattr(measured.content, "ports"):
            raise TypeError("aggregate leaders require content with a ports() method")
        ports = measured.content.ports(ax, content_bbox, edge=edge)
        # The external leader always terminates at the complete rectangle's
        # side midpoint. Optional branches stay on that side boundary.
        segments = [
            [placement.anchor, placement.elbow],
            [placement.elbow, placement.connection],
            *[[placement.connection, (placement.connection[0], port[1])] for port in ports],
        ]
        collection_style = dict(leader_style)
        collection_style.pop("solid_capstyle", None)
        collection_style.pop("solid_joinstyle", None)
        leader = LineCollection(segments, transform=ax.figure.dpi_scale_trans, clip_on=False, **collection_style)
        ax.add_collection(leader)
    elif measured.leader_mode == "none":
        leader, = ax.plot([], [], **leader_style)
    else:
        leader, = ax.plot(
            [placement.anchor[0], placement.elbow[0], placement.line_end[0]],
            [placement.anchor[1], placement.elbow[1], placement.line_end[1]],
            transform=ax.figure.dpi_scale_trans,
            clip_on=False,
            **leader_style,
        )
    marker_style = {
        "marker": "o",
        "markersize": theme.marker_size,
        "markerfacecolor": color,
        "markeredgecolor": theme.ink,
        "markeredgewidth": theme.marker_edge_width,
        "linestyle": "none",
        "zorder": 5,
        **node.marker_style,
    }
    marker, = ax.plot(
        [placement.anchor[0]],
        [placement.anchor[1]],
        transform=ax.figure.dpi_scale_trans,
        clip_on=False,
        **marker_style,
    )

    title_artists = []
    content_artists = []

    if measured.leader_mode == "fanout":
        for part, part_rect in zip(measured.parts, placement.content_rects or []):
            part_bbox = Bbox.from_extents(
                part_rect.x0 + measured.padding_x_px,
                part_rect.y0 + measured.padding_y_px,
                part_rect.x1 - measured.padding_x_px,
                part_rect.y1 - measured.padding_y_px,
            )
            content_bboxes.append(part_bbox)
            content_artists.extend(part.draw(ax, part_bbox, fit=node.fit))
        if content_bboxes:
            content_bbox = Bbox.union(content_bboxes)
    elif measured.content is not None and content_bbox.height > 0:
        content_artists = measured.content.draw(ax, content_bbox, fit=node.fit)
    if node.title:
        title_style = {
            "fontsize": theme.title_size,
            "fontfamily": theme.font_family,
            "fontweight": theme.title_weight,
            "color": theme.ink,
            **node.title_style,
        }
        lines = [line for line in node.title.splitlines()]
        title_content = TextContent(
            lines,
            align="left",
            fontsize=title_style.pop("fontsize"),
            fontfamily=title_style.pop("fontfamily"),
            color=title_style.pop("color"),
            style=title_style,
        )
        title_artists = title_content.draw(ax, title_bbox)
    return NodeArtists(
        node=node,
        marker=marker,
        leader=leader,
        title=title_artists,
        content=content_artists,
        bbox=rect,
        title_bbox=title_bbox,
        content_bbox=content_bbox,
        content_bboxes=content_bboxes,
        anchor=placement.anchor,
        elbow=placement.elbow,
        connection=placement.connection,
        elbows=list(placement.elbows or [placement.elbow]),
        connections=list(placement.connections or [placement.connection]),
    )


def timelineplot(
    data=None,
    *,
    nodes: Sequence[Node] | None = None,
    x=None,
    title=None,
    content=None,
    hue=None,
    side="top",
    lean="right",
    width=None,
    height=None,
    fit="contain",
    leader_mode="auto",
    layout: Layout | None = None,
    theme: Theme | None = None,
    palette: Mapping[str, str] | None = None,
    ax=None,
    figsize: tuple[float, float] | None = None,
    xlim=None,
    xticks=None,
    baseline_extent=None,
    legend: bool | str = True,
    despine: bool = True,
    rc: Mapping[str, Any] | None = None,
) -> TimelinePlot:
    """Plot a collision-aware timeline from nodes or tidy records.

    This function intentionally accepts ``ax=`` and returns all created artists,
    making it composable with ordinary Matplotlib and seaborn figures.
    """
    layout = layout or Layout()
    theme = theme or PAPER
    if palette is not None:
        theme = theme.evolve(palette=dict(palette))
    if nodes is not None and data is not None:
        raise TypeError("Pass either nodes or data, not both")
    if nodes is None:
        nodes = _nodes_from_data(
            data,
            x=x,
            title=title,
            content=content,
            hue=hue,
            side=side,
            lean=lean,
            width=width,
            height=height,
            fit=fit,
            leader_mode=leader_mode,
        )
    nodes = list(nodes)
    if not nodes:
        raise ValueError("At least one node is required")

    with plotting_context(theme, rc):
        if ax is None:
            _, ax = plt.subplots(figsize=figsize or (7.2, 4.2))
        figure = ax.figure
        figure.set_facecolor(theme.background)
        ax.set_facecolor(theme.background)
        if xlim is not None:
            ax.set_xlim(*xlim)
        else:
            ax.update_datalim([(ax.convert_xunits(node.x), 0) for node in nodes])
            ax.autoscale_view(scalex=True, scaley=False)
        ax.set_ylim(0, 1)
        if xticks is not None:
            ax.set_xticks(xticks)
        ax.set_yticks([])
        ax.grid(False)

        left, right = baseline_extent if baseline_extent is not None else ax.get_xlim()
        baseline, = ax.plot(
            [left, right],
            [layout.baseline, layout.baseline],
            transform=ax.get_xaxis_transform(),
            color=theme.baseline,
            linewidth=theme.line_width,
            zorder=1,
        )
        figure.canvas.draw()
        renderer = figure.canvas.get_renderer()
        contents = [coerce_content(node.content, fontsize=theme.font_size, color=theme.ink, fontfamily=theme.font_family) for node in nodes]
        measured = [measure_node(node, value, renderer, layout, theme) for node, value in zip(nodes, contents)]
        placements = compute_layout(ax, measured, layout, renderer)
        scale = 1.0 / renderer.dpi
        for placement in placements:
            placement.anchor = tuple(value * scale for value in placement.anchor)
            placement.elbow = tuple(value * scale for value in placement.elbow)
            placement.connection = tuple(value * scale for value in placement.connection)
            if placement.elbows is not None:
                placement.elbows = [tuple(value * scale for value in point) for point in placement.elbows]
            if placement.connections is not None:
                placement.connections = [tuple(value * scale for value in point) for point in placement.connections]
            if placement.content_rects is not None:
                placement.content_rects = [
                    Bbox.from_extents(*(value * scale for value in rect.extents))
                    for rect in placement.content_rects
                ]
            placement.rect = Bbox.from_extents(*(value * scale for value in placement.rect.extents))
            placement.measured.width_px *= scale
            placement.measured.height_px *= scale
            placement.measured.title_height_px *= scale
            placement.measured.content_height_px *= scale
            placement.measured.padding_x_px *= scale
            placement.measured.padding_y_px *= scale
            placement.measured.gap_px *= scale
        rendered_nodes = [_draw_node(ax, placement, theme) for placement in placements]

        legend_artist = None
        categories = list(dict.fromkeys(node.category for node in nodes if node.category is not None))
        if legend and categories:
            handles = [
                Line2D([], [], marker="o", linestyle="none", markersize=theme.marker_size, markerfacecolor=theme.color_for(category),
                       markeredgecolor=theme.ink, markeredgewidth=theme.marker_edge_width, label=category)
                for category in categories
            ]
            legend_artist = ax.legend(handles=handles, title=None if legend is True else str(legend), frameon=False)
        if despine:
            sns.despine(ax=ax, left=True, right=True, top=True, bottom=False)
        return TimelinePlot(figure=figure, ax=ax, baseline=baseline, nodes=rendered_nodes, legend=legend_artist)
