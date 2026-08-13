"""Stable artist containers returned by the plotting API."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from matplotlib.artist import Artist
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.transforms import Bbox

from .model import Node


@dataclass
class NodeArtists:
    """Artists and final figure-inch bounds for one node."""

    node: Node
    marker: Artist
    leader: Artist
    title: list[Artist] = field(default_factory=list)
    content: list[Artist] = field(default_factory=list)
    bbox: Bbox | None = None
    title_bbox: Bbox | None = None
    content_bbox: Bbox | None = None
    content_bboxes: list[Bbox] = field(default_factory=list)
    anchor: tuple[float, float] | None = None
    elbow: tuple[float, float] | None = None
    connection: tuple[float, float] | None = None
    elbows: list[tuple[float, float]] = field(default_factory=list)
    connections: list[tuple[float, float]] = field(default_factory=list)


@dataclass
class TimelinePlot:
    """The rendered timeline, suitable for post-hoc Matplotlib customization."""

    figure: Figure
    ax: Axes
    baseline: Artist
    nodes: list[NodeArtists]
    legend: Artist | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def by_id(self, node_id: str) -> NodeArtists:
        """Return the artists belonging to a node id."""
        for item in self.nodes:
            if item.node.id == node_id:
                return item
        raise KeyError(node_id)
