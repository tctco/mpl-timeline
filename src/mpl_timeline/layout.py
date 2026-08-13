"""Renderer-aware measurement and analytic nested timeline layout."""

from __future__ import annotations

import math
from dataclasses import dataclass

from matplotlib.font_manager import FontProperties
from matplotlib.transforms import Bbox

from .content import Content, Size, TextContent
from .model import Layout, Node
from .theme import Theme


@dataclass
class MeasuredNode:
    node: Node
    content: Content | None
    width_px: float
    height_px: float
    title_height_px: float
    content_height_px: float
    padding_x_px: float
    padding_y_px: float
    gap_px: float
    leader_mode: str
    parts: tuple[Content, ...] = ()
    part_widths_px: tuple[float, ...] = ()
    part_heights_px: tuple[float, ...] = ()


@dataclass
class Placement:
    measured: MeasuredNode
    rect: Bbox
    anchor: tuple[float, float]
    elbow: tuple[float, float]
    connection: tuple[float, float]
    level_px: float
    elbows: list[tuple[float, float]] | None = None
    connections: list[tuple[float, float]] | None = None
    content_rects: list[Bbox] | None = None

    @property
    def line_end(self) -> tuple[float, float]:
        """Backward-readable alias for the rectangle connection point."""
        return self.connection


def _clamp(value: float, lower: float | None, upper: float | None) -> float:
    if lower is not None:
        value = max(value, lower)
    if upper is not None:
        value = min(value, upper)
    return value


def measure_node(node: Node, content: Content | None, renderer, layout: Layout, theme: Theme) -> MeasuredNode:
    """Measure the title zone, content zone, and enclosing rectangle."""
    px = renderer.points_to_pixels
    padding_x = px(layout.card_padding[0])
    padding_y = px(layout.card_padding[1])
    gap = px(layout.title_gap) if node.title and content is not None else 0.0

    title_width = title_height = 0.0
    if node.title:
        style = {"family": theme.font_family, "size": theme.title_size, "weight": theme.title_weight, **node.title_style}
        font = FontProperties(
            family=style.get("fontfamily", style.get("family", theme.font_family)),
            size=style.get("fontsize", style.get("size", theme.title_size)),
            weight=style.get("fontweight", style.get("weight", theme.title_weight)),
        )
        widths: list[float] = []
        heights: list[float] = []
        for line in node.title.splitlines() or [""]:
            width, height, descent = renderer.get_text_width_height_descent(line or "Ag", font, ismath=False)
            widths.append(width)
            heights.append(max(height + descent, px(font.get_size_in_points() * 1.15)))
        title_width = max(widths, default=0.0)
        title_height = sum(heights)

    requested_width_px = None if node.width is None else px(node.width)
    inner_width_pt = None if requested_width_px is None else max(0.0, node.width - 2 * layout.card_padding[0])

    leader_mode = node.leader_mode
    if leader_mode == "auto":
        leader_mode = (
            "fanout"
            if node.title is None and isinstance(content, TextContent) and len(content.lines) > 1
            else "elbow"
        )
    if leader_mode == "fanout":
        if node.title is not None:
            raise ValueError("fanout leaders represent independent content rows and cannot also have a node title")
        if not isinstance(content, TextContent):
            raise TypeError("fanout leaders require TextContent or a sequence of text lines")
        parts = content.split_lines()
        if not parts:
            raise ValueError("fanout leaders require at least one content line")
        sizes = tuple(part.measure(renderer, width=inner_width_pt) for part in parts)
        natural_sizes = tuple(part.measure(renderer) for part in parts)
        # Preserve a small renderer tolerance so a line measured at its natural
        # width does not wrap because of sub-pixel round-off during drawing.
        width_tolerance = px(0.5)
        part_widths = tuple(
            px(min(natural.width, inner_width_pt) if inner_width_pt is not None else natural.width)
            + width_tolerance
            + 2 * padding_x
            for natural in natural_sizes
        )
        part_heights = tuple(px(size.height) + 2 * padding_y for size in sizes)
        natural_width = max(part_widths, default=0.0)
        natural_height = sum(part_heights)
        width = requested_width_px if requested_width_px is not None else natural_width
        height = px(node.height) if node.height is not None else natural_height
        width = _clamp(width, None if node.min_width is None else px(node.min_width), None if node.max_width is None else px(node.max_width))
        height = _clamp(height, None if node.min_height is None else px(node.min_height), None if node.max_height is None else px(node.max_height))
        if node.height is not None and not math.isclose(height, natural_height, abs_tol=0.25):
            scale = height / natural_height
            part_heights = tuple(value * scale for value in part_heights)
        return MeasuredNode(
            node=node,
            content=content,
            width_px=width,
            height_px=height,
            title_height_px=0.0,
            content_height_px=height,
            padding_x_px=padding_x,
            padding_y_px=padding_y,
            gap_px=0.0,
            leader_mode=leader_mode,
            parts=parts,
            part_widths_px=part_widths,
            part_heights_px=part_heights,
        )

    content_size = content.measure(renderer, width=inner_width_pt) if content is not None else Size(0.0, 0.0)
    content_width = px(content_size.width)
    content_height = px(content_size.height)
    natural_width = max(title_width, content_width) + 2 * padding_x
    natural_height = title_height + content_height + gap + 2 * padding_y

    width = requested_width_px if requested_width_px is not None else natural_width
    height = px(node.height) if node.height is not None else natural_height
    width = _clamp(width, None if node.min_width is None else px(node.min_width), None if node.max_width is None else px(node.max_width))
    height = _clamp(height, None if node.min_height is None else px(node.min_height), None if node.max_height is None else px(node.max_height))

    available_content_height = max(0.0, height - 2 * padding_y - title_height - gap)
    return MeasuredNode(
        node=node,
        content=content,
        width_px=width,
        height_px=height,
        title_height_px=title_height,
        content_height_px=available_content_height,
        padding_x_px=padding_x,
        padding_y_px=padding_y,
        gap_px=gap,
        leader_mode=leader_mode,
    )


def _candidate(measured: MeasuredNode, anchor, rise_px: float, layout: Layout, renderer) -> Placement:
    """Construct geometry from one analytically selected diagonal rise."""
    node = measured.node
    side_sign = 1.0 if node.side == "top" else -1.0
    lean_sign = 1.0 if node.lean == "right" else -1.0
    horizontal_direction = node.lean if layout.horizontal_direction == "auto" else layout.horizontal_direction
    horizontal_sign = 1.0 if horizontal_direction == "right" else -1.0
    if measured.leader_mode == "fanout":
        horizontal_length = renderer.points_to_pixels(layout.horizontal_length)
        top = anchor[1] + side_sign * rise_px + measured.height_px / 2
        diagonal_run = rise_px / math.tan(math.radians(layout.leader_angle))
        elbow_x = anchor[0] + lean_sign * diagonal_run
        cursor = top
        elbows: list[tuple[float, float]] = []
        connections: list[tuple[float, float]] = []
        content_rects: list[Bbox] = []
        for width, height in zip(measured.part_widths_px, measured.part_heights_px):
            centre_y = cursor - height / 2
            elbow = (elbow_x, centre_y)
            connection = (elbow[0] + horizontal_sign * horizontal_length, centre_y)
            rect_x0 = connection[0] if horizontal_sign > 0 else connection[0] - width
            content_rects.append(Bbox.from_bounds(rect_x0, cursor - height, width, height))
            elbows.append(elbow)
            connections.append(connection)
            cursor -= height
        rect = Bbox.union(content_rects)
        return Placement(
            measured,
            rect,
            anchor,
            elbows[0],
            connections[0],
            rise_px,
            elbows=elbows,
            connections=connections,
            content_rects=content_rects,
        )

    diagonal_run = rise_px / math.tan(math.radians(layout.leader_angle))
    elbow = (anchor[0] + lean_sign * diagonal_run, anchor[1] + side_sign * rise_px)
    horizontal_length = renderer.points_to_pixels(layout.horizontal_length)
    connection = (elbow[0] + horizontal_sign * horizontal_length, elbow[1])

    # The terminal segment touches the side midpoint of the complete rectangle.
    rect_x0 = connection[0] if horizontal_sign > 0 else connection[0] - measured.width_px
    rect_y0 = connection[1] - measured.height_px / 2
    rect = Bbox.from_bounds(rect_x0, rect_y0, measured.width_px, measured.height_px)
    return Placement(measured, rect, anchor, elbow, connection, rise_px)


def _x_overlap(first: Bbox, second: Bbox, padding: float) -> bool:
    return first.x0 < second.x1 + padding and second.x0 < first.x1 + padding


def _segment_intersects_bbox(start, end, bbox: Bbox, padding: float) -> bool:
    """Liang-Barsky segment/expanded-rectangle intersection test."""
    box = Bbox.from_extents(bbox.x0 - padding, bbox.y0 - padding, bbox.x1 + padding, bbox.y1 + padding)
    x0, y0 = start
    x1, y1 = end
    dx, dy = x1 - x0, y1 - y0
    p = (-dx, dx, -dy, dy)
    q = (x0 - box.x0, box.x1 - x0, y0 - box.y0, box.y1 - y0)
    lower, upper = 0.0, 1.0
    for coefficient, distance in zip(p, q):
        if coefficient == 0:
            if distance < 0:
                return False
            continue
        ratio = distance / coefficient
        if coefficient < 0:
            lower = max(lower, ratio)
        else:
            upper = min(upper, ratio)
        if lower > upper:
            return False
    return True


def _leader_hits_rect(placement: Placement, rect: Bbox, padding: float) -> bool:
    elbows = placement.elbows or [placement.elbow]
    connections = placement.connections or [placement.connection]
    return any(
        _segment_intersects_bbox(placement.anchor, elbow, rect, padding)
        or _segment_intersects_bbox(elbow, connection, rect, padding)
        for elbow, connection in zip(elbows, connections)
    )


def _content_rects(placement: Placement) -> list[Bbox]:
    """Return actual occupied row boxes instead of a conservative group box."""
    return placement.content_rects or [placement.rect]


def _leader_hits_content(leader: Placement, content: Placement, padding: float) -> bool:
    return any(_leader_hits_rect(leader, rect, padding) for rect in _content_rects(content))


def _far_edge_distance(placement: Placement, baseline_y: float) -> float:
    if placement.measured.node.side == "top":
        return placement.rect.y1 - baseline_y
    return baseline_y - placement.rect.y0


def _content_conflict(candidate: Placement, other: Placement, padding: float) -> bool:
    """Return whether rectangles or leader segments compete for content space."""
    for first in _content_rects(candidate):
        for second in _content_rects(other):
            if _x_overlap(first, second, padding):
                vertical_overlap = first.y0 < second.y1 + padding and second.y0 < first.y1 + padding
                if vertical_overlap:
                    return True
    return _leader_hits_content(candidate, other, padding) or _leader_hits_content(other, candidate, padding)


def _within_axes(candidate: Placement, axes_bbox: Bbox, padding: float) -> bool:
    return (
        candidate.rect.x0 >= axes_bbox.x0 + padding
        and candidate.rect.x1 <= axes_bbox.x1 - padding
        and candidate.rect.y0 >= axes_bbox.y0 + padding
        and candidate.rect.y1 <= axes_bbox.y1 - padding
    )


def _minimum_rise(measured: MeasuredNode, layout: Layout, renderer) -> float:
    requested = 0.0 if measured.node.level is None else renderer.points_to_pixels(measured.node.level)
    return max(
        renderer.points_to_pixels(layout.minimum_level),
        measured.height_px / 2 + renderer.points_to_pixels(layout.axis_margin),
        requested,
    )


def _preferred_rise(measured: MeasuredNode, layout: Layout, renderer) -> float:
    return max(
        _minimum_rise(measured, layout, renderer),
        measured.height_px / 2 + renderer.points_to_pixels(layout.preferred_axis_margin),
    )


def _compact_side_to_axes(
    placements: list[Placement],
    side: str,
    axes_bbox: Bbox,
    axes_padding: float,
    layout: Layout,
    renderer,
) -> None:
    """Reclaim preferred axis whitespace without crossing the hard margin."""
    group = [placement for placement in placements if placement.measured.node.side == side]
    if not group:
        return
    if side == "top":
        overflow = max(0.0, max(item.rect.y1 for item in group) - (axes_bbox.y1 - axes_padding))
    else:
        overflow = max(0.0, (axes_bbox.y0 + axes_padding) - min(item.rect.y0 for item in group))
    if overflow <= 0:
        return

    reclaimable = min(item.level_px - _minimum_rise(item.measured, layout, renderer) for item in group)
    shift = min(overflow, max(0.0, reclaimable))
    if shift <= 0:
        return
    replacements = {
        id(item): _candidate(item.measured, item.anchor, item.level_px - shift, layout, renderer)
        for item in group
    }
    for index, item in enumerate(placements):
        replacement = replacements.get(id(item))
        if replacement is not None:
            placements[index] = replacement


def compute_layout(ax, measured_nodes: list[MeasuredNode], layout: Layout, renderer) -> list[Placement]:
    """Place nodes using deterministic near-to-far nesting.

    For right-leaning diagonals, rightmost anchors are placed closest to the
    axis and conflicting nodes to their left are stacked farther away. For
    left-leaning diagonals the order is reversed. Heights are derived from the
    measured rectangles rather than searched in fixed increments.
    """
    axes_bbox = ax.get_window_extent(renderer)
    collision_padding = renderer.points_to_pixels(layout.collision_padding)
    axes_padding = renderer.points_to_pixels(layout.axes_padding)
    placements: list[Placement] = []

    def anchor_x(item: MeasuredNode) -> float:
        return float(ax.transData.transform((ax.convert_xunits(item.node.x), 0))[0])

    def sort_key(item: MeasuredNode):
        # Near-to-axis nesting order required by the leader lean.
        nested_x = -anchor_x(item) if item.node.lean == "right" else anchor_x(item)
        return item.node.side, item.node.lean, nested_x

    for measured in sorted(measured_nodes, key=sort_key):
        node = measured.node
        anchor = tuple(ax.get_xaxis_transform().transform((ax.convert_xunits(node.x), layout.baseline)))
        baseline_y = anchor[1]
        rise = _preferred_rise(measured, layout, renderer)

        # Each conflict produces an exact lower bound for the new rectangle's
        # centre. Since nodes are visited near-to-far, the new node is always
        # the one moved away from the axis.
        for _ in range(len(placements) + 2):
            candidate = _candidate(measured, anchor, rise, layout, renderer)
            new_rise = rise
            for other in placements:
                if node.side != other.measured.node.side:
                    continue
                if _content_conflict(candidate, other, collision_padding):
                    required = _far_edge_distance(other, baseline_y) + measured.height_px / 2 + collision_padding
                    new_rise = max(new_rise, required)
            if math.isclose(new_rise, rise, rel_tol=0.0, abs_tol=0.25):
                break
            rise = new_rise
        candidate = _candidate(measured, anchor, rise, layout, renderer)

        blocking = [
            other
            for other in placements
            if node.side == other.measured.node.side and _leader_hits_content(candidate, other, collision_padding)
        ]
        if blocking:
            blocker = blocking[0].measured.node
            raise RuntimeError(
                f"Leader for node {node.id or node.title or node.x!r} intersects content of "
                f"{blocker.id or blocker.title or blocker.x!r}. Increase leader_angle, reduce card width, "
                "or split the nodes across sides."
            )
        placements.append(candidate)

    if layout.constrain_to_axes:
        _compact_side_to_axes(placements, "top", axes_bbox, axes_padding, layout, renderer)
        _compact_side_to_axes(placements, "bottom", axes_bbox, axes_padding, layout, renderer)
        outside = [candidate for candidate in placements if not _within_axes(candidate, axes_bbox, axes_padding)]
        if outside:
            node = outside[0].measured.node
            raise RuntimeError(
                f"Node {node.id or node.title or node.x!r} does not fit inside the axes after elastic margin "
                "compaction reached axis_margin. Increase figsize, expand xlim, reduce its dimensions, "
                "or reduce axis_margin/minimum_level."
            )
    return placements
