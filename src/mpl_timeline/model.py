"""Public data models for timeline composition."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Mapping, Sequence

from .content import ContentLike


Side = Literal["top", "bottom"]
Lean = Literal["left", "right"]
Direction = Literal["auto", "left", "right"]
Fit = Literal["contain", "cover", "stretch"]
LeaderMode = Literal["auto", "fanout", "elbow", "aggregate", "none"]


@dataclass(frozen=True)
class Node:
    """One point-anchored timeline node.

    Dimensions are in points and describe the complete title/content card.
    Leaving them as ``None`` lets rendered content determine the size.
    """

    x: Any
    title: str | None = None
    content: ContentLike | None = None
    id: str | None = None
    side: Side = "top"
    lean: Lean = "right"
    category: str | None = None
    width: float | None = None
    height: float | None = None
    min_width: float | None = None
    max_width: float | None = None
    min_height: float | None = None
    max_height: float | None = None
    fit: Fit = "contain"
    leader_mode: LeaderMode = "auto"
    level: float | None = None
    title_style: Mapping[str, Any] = field(default_factory=dict)
    marker_style: Mapping[str, Any] = field(default_factory=dict)
    leader_style: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.side not in ("top", "bottom"):
            raise ValueError("side must be 'top' or 'bottom'")
        if self.lean not in ("left", "right"):
            raise ValueError("lean must be 'left' or 'right'")
        if self.fit not in ("contain", "cover", "stretch"):
            raise ValueError("fit must be 'contain', 'cover', or 'stretch'")
        if self.leader_mode not in ("auto", "fanout", "elbow", "aggregate", "none"):
            raise ValueError("leader_mode must be 'auto', 'fanout', 'elbow', 'aggregate', or 'none'")
        for name in ("width", "height", "min_width", "max_width", "min_height", "max_height", "level"):
            value = getattr(self, name)
            if value is not None and value <= 0:
                raise ValueError(f"{name} must be positive")


@dataclass(frozen=True)
class Layout:
    """Display-coordinate layout controls, all expressed in points.

    ``leader_angle`` is measured from the horizontal axis. ``lean`` belongs to
    each node and controls the diagonal direction. By default, the terminal
    horizontal segment follows that lean; an explicit direction forces all
    nodes to use the requested direction.
    """

    baseline: float = 0.52
    minimum_level: float = 48.0
    axis_margin: float = 8.0
    preferred_axis_margin: float = 14.0
    leader_angle: float = 82.0
    horizontal_length: float = 10.0
    horizontal_direction: Direction = "auto"
    collision_padding: float = 5.0
    axes_padding: float = 3.0
    constrain_to_axes: bool = True
    card_padding: tuple[float, float] = (4.0, 3.0)
    title_gap: float = 3.0

    def __post_init__(self) -> None:
        if not 0 < self.leader_angle < 90:
            raise ValueError("leader_angle must be between 0 and 90 degrees")
        if self.horizontal_direction not in ("auto", "left", "right"):
            raise ValueError("horizontal_direction must be 'auto', 'left', or 'right'")
        for name in (
            "minimum_level",
            "axis_margin",
            "preferred_axis_margin",
            "horizontal_length",
            "collision_padding",
            "axes_padding",
        ):
            if getattr(self, name) < 0:
                raise ValueError(f"{name} must be non-negative")
        if self.preferred_axis_margin < self.axis_margin:
            raise ValueError("preferred_axis_margin must be greater than or equal to axis_margin")


@dataclass
class Timeline:
    """A reusable timeline specification."""

    nodes: Sequence[Node]
    layout: Layout = field(default_factory=Layout)

    def plot(self, **kwargs):
        """Render this timeline using :func:`mpl_timeline.timelineplot`."""
        from .plotting import timelineplot

        return timelineplot(nodes=self.nodes, layout=self.layout, **kwargs)
