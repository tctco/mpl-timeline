"""Content primitives rendered inside timeline nodes."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol, Sequence, runtime_checkable

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.artist import Artist
from matplotlib.font_manager import FontProperties
from matplotlib.image import BboxImage
from matplotlib.transforms import Bbox, IdentityTransform


@dataclass(frozen=True)
class Size:
    width: float
    height: float


@dataclass(frozen=True)
class TextLine:
    """One independently styled line in :class:`TextContent`."""

    text: str
    style: Mapping[str, Any] = field(default_factory=dict)


@runtime_checkable
class Content(Protocol):
    """Protocol for user-defined node content."""

    def measure(self, renderer, width: float | None = None, height: float | None = None) -> Size:
        """Return the desired size in points."""

    def draw(self, ax: plt.Axes, bbox: Bbox, *, fit: str = "contain") -> list[Artist]:
        """Draw inside a figure-inch bbox and return created artists."""

ContentLike = Content | str | Sequence[str | TextLine]


def _points_per_pixel(renderer) -> float:
    return 1.0 / renderer.points_to_pixels(1.0)


def _wrap_line(text: str, renderer, font: FontProperties, max_width_px: float | None) -> list[str]:
    if max_width_px is None or not text.strip():
        return [text]
    words = text.split()
    if not words:
        return [""]
    result: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        candidate_width, _, _ = renderer.get_text_width_height_descent(candidate, font, ismath=False)
        if candidate_width <= max_width_px:
            current = candidate
        else:
            result.append(current)
            current = word
    result.append(current)
    return result


class TextContent:
    """Rich multi-line text with per-line styles and width-aware wrapping."""

    def __init__(
        self,
        lines: str | Sequence[str | TextLine],
        *,
        fontsize: float = 7.5,
        color: str = "#26343D",
        fontfamily: str = "Arial",
        line_spacing: float = 1.25,
        align: str = "left",
        style: Mapping[str, Any] | None = None,
    ) -> None:
        if isinstance(lines, str):
            lines = lines.splitlines() or [""]
        self.lines = tuple(line if isinstance(line, TextLine) else TextLine(str(line)) for line in lines)
        self.fontsize = fontsize
        self.color = color
        self.fontfamily = fontfamily
        self.line_spacing = line_spacing
        self.align = align
        self.style = dict(style or {})

    def split_lines(self) -> tuple["TextContent", ...]:
        """Return independently measurable content, one item per logical line."""
        return tuple(
            TextContent(
                [line],
                fontsize=self.fontsize,
                color=self.color,
                fontfamily=self.fontfamily,
                line_spacing=self.line_spacing,
                align=self.align,
                style=self.style,
            )
            for line in self.lines
        )

    def _layout(self, renderer, width: float | None) -> tuple[list[tuple[str, dict[str, Any], float, float]], Size]:
        point_per_px = _points_per_pixel(renderer)
        max_width_px = None if width is None else width / point_per_px
        output: list[tuple[str, dict[str, Any], float, float]] = []
        widest_px = 0.0
        total_px = 0.0
        for line in self.lines:
            style = {**self.style, **line.style}
            font = FontProperties(
                family=style.get("fontfamily", self.fontfamily),
                size=style.get("fontsize", self.fontsize),
                weight=style.get("fontweight", style.get("weight", "normal")),
                style=style.get("fontstyle", "normal"),
            )
            wrapped = _wrap_line(line.text, renderer, font, max_width_px)
            for value in wrapped:
                width_px, height_px, descent_px = renderer.get_text_width_height_descent(value or "Ag", font, ismath=False)
                line_height_px = max(height_px + descent_px, renderer.points_to_pixels(font.get_size_in_points() * self.line_spacing))
                output.append((value, style, width_px, line_height_px))
                widest_px = max(widest_px, width_px)
                total_px += line_height_px
        return output, Size(widest_px * point_per_px, total_px * point_per_px)

    def measure(self, renderer, width: float | None = None, height: float | None = None) -> Size:
        _, size = self._layout(renderer, width)
        return Size(width if width is not None else size.width, height if height is not None else size.height)

    def draw(self, ax: plt.Axes, bbox: Bbox, *, fit: str = "contain") -> list[Artist]:
        renderer = ax.figure.canvas.get_renderer()
        layout, _ = self._layout(renderer, bbox.width * 72.0)
        artists: list[Artist] = []
        y = bbox.y1
        for value, style, width_px, line_height_px in layout:
            line_height_in = line_height_px / renderer.dpi
            y -= line_height_in / 2
            if self.align == "center":
                x, ha = bbox.x0 + bbox.width / 2, "center"
            elif self.align == "right":
                x, ha = bbox.x1, "right"
            else:
                x, ha = bbox.x0, "left"
            kwargs = {**self.style, **style}
            kwargs.setdefault("fontsize", self.fontsize)
            kwargs.setdefault("color", self.color)
            kwargs.setdefault("fontfamily", self.fontfamily)
            kwargs.pop("weight", None)
            artist = ax.text(
                x,
                y,
                value,
                ha=ha,
                va="center",
                transform=ax.figure.dpi_scale_trans,
                clip_on=False,
                **kwargs,
            )
            artists.append(artist)
            y -= line_height_in / 2
        return artists

    def ports(self, ax: plt.Axes, bbox: Bbox, *, edge: str = "left") -> list[tuple[float, float]]:
        renderer = ax.figure.canvas.get_renderer()
        layout, _ = self._layout(renderer, bbox.width * 72.0)
        x = bbox.x0 if edge == "left" else bbox.x1
        points = []
        y = bbox.y1
        for _, _, _, line_height_px in layout:
            line_height_in = line_height_px / renderer.dpi
            y -= line_height_in / 2
            points.append((x, y))
            y -= line_height_in / 2
        return points


class ImageContent:
    """Raster content from an array, Pillow image, or file path."""

    def __init__(self, image, *, dpi: float = 96.0) -> None:
        if isinstance(image, (str, Path)):
            try:
                from PIL import Image
            except ImportError as exc:
                raise ImportError("ImageContent paths require mpl-timeline[image]") from exc
            image = Image.open(image)
        self.array = np.asarray(image)
        self.dpi = dpi

    def measure(self, renderer, width: float | None = None, height: float | None = None) -> Size:
        natural_width = self.array.shape[1] * 72.0 / self.dpi
        natural_height = self.array.shape[0] * 72.0 / self.dpi
        return _fit_size(natural_width, natural_height, width, height, "contain")

    def draw(self, ax: plt.Axes, bbox: Bbox, *, fit: str = "contain") -> list[Artist]:
        target = _fit_bbox(bbox, self.array.shape[1], self.array.shape[0], fit)
        artist = BboxImage(
            target,
            interpolation="lanczos",
            origin="upper",
            clip_on=(fit == "cover"),
            transform=ax.figure.dpi_scale_trans,
        )
        artist.set_data(self.array)
        ax.add_artist(artist)
        return [artist]

    def ports(self, ax: plt.Axes, bbox: Bbox, *, edge: str = "left") -> list[tuple[float, float]]:
        return [(bbox.x0 if edge == "left" else bbox.x1, bbox.y0 + bbox.height / 2)]


class CallbackContent:
    """Adapter for arbitrary Matplotlib drawing callbacks."""

    def __init__(
        self,
        draw: Callable[[plt.Axes, Bbox, str], Sequence[Artist]],
        size: Size | tuple[float, float] | Callable[[Any, float | None, float | None], Size],
    ) -> None:
        self._draw = draw
        self._size = size if callable(size) else Size(*size) if not isinstance(size, Size) else size

    def measure(self, renderer, width: float | None = None, height: float | None = None) -> Size:
        natural = self._size(renderer, width, height) if callable(self._size) else self._size
        return _fit_size(natural.width, natural.height, width, height, "contain")

    def draw(self, ax: plt.Axes, bbox: Bbox, *, fit: str = "contain") -> list[Artist]:
        return list(self._draw(ax, bbox, fit))

    def ports(self, ax: plt.Axes, bbox: Bbox, *, edge: str = "left") -> list[tuple[float, float]]:
        return [(bbox.x0 if edge == "left" else bbox.x1, bbox.y0 + bbox.height / 2)]


def coerce_content(value: ContentLike | None, **text_style) -> Content | None:
    if value is None:
        return None
    if isinstance(value, str):
        return TextContent(value, **text_style)
    if isinstance(value, Sequence) and not isinstance(value, (bytes, np.ndarray)):
        return TextContent(value, **text_style)
    if isinstance(value, Content):
        return value
    raise TypeError("content must implement Content, or be text/a sequence of text lines")


def _fit_size(natural_width: float, natural_height: float, width: float | None, height: float | None, fit: str) -> Size:
    if width is None and height is None:
        return Size(natural_width, natural_height)
    if width is None:
        return Size(natural_width * height / natural_height, height)
    if height is None:
        return Size(width, natural_height * width / natural_width)
    return Size(width, height)


def _fit_bbox(bbox: Bbox, natural_width: float, natural_height: float, fit: str) -> Bbox:
    if fit == "stretch":
        return bbox
    scale = max(bbox.width / natural_width, bbox.height / natural_height) if fit == "cover" else min(
        bbox.width / natural_width, bbox.height / natural_height
    )
    width = natural_width * scale
    height = natural_height * scale
    return Bbox.from_bounds(bbox.x0 + (bbox.width - width) / 2, bbox.y0 + (bbox.height - height) / 2, width, height)
