"""Composable, collision-aware timelines for Matplotlib."""

from .artists import NodeArtists, TimelinePlot
from .content import CallbackContent, Content, ImageContent, Size, TextContent, TextLine
from .io import savefig
from .model import Layout, Node, Timeline
from .plotting import timelineplot
from .theme import PAPER, Theme, plotting_context, set_theme
from .svg import SVGContent

__version__ = "0.4.0"

__all__ = [
    "CallbackContent",
    "Content",
    "ImageContent",
    "Layout",
    "Node",
    "NodeArtists",
    "PAPER",
    "Size",
    "SVGContent",
    "TextContent",
    "TextLine",
    "Theme",
    "Timeline",
    "TimelinePlot",
    "plotting_context",
    "savefig",
    "set_theme",
    "timelineplot",
]
