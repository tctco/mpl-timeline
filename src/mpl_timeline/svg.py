"""Optional vector SVG content for Matplotlib."""

from __future__ import annotations

import re
from pathlib import Path
from xml.etree import ElementTree

from matplotlib.artist import Artist
from matplotlib.patches import PathPatch
from matplotlib.transforms import Affine2D, Bbox

from .content import Size, _fit_bbox, _fit_size


_NUMBER = r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?"


def _length(value: str | None, default: float) -> float:
    if not value:
        return default
    match = re.search(_NUMBER, value)
    return float(match.group()) if match else default


def _style(element) -> dict[str, str]:
    result = {}
    for part in element.attrib.get("style", "").split(";"):
        if ":" in part:
            key, value = part.split(":", 1)
            result[key.strip()] = value.strip()
    for key in ("fill", "stroke", "stroke-width", "fill-opacity", "stroke-opacity"):
        if key in element.attrib:
            result[key] = element.attrib[key]
    return result


class SVGContent:
    """Vector SVG path content; remains vector in PDF and SVG exports."""

    def __init__(self, svg: str | Path, *, width: float | None = None, height: float | None = None) -> None:
        if isinstance(svg, Path) or (isinstance(svg, str) and not svg.lstrip().startswith("<")):
            svg = Path(svg).read_text(encoding="utf-8")
        self.svg = str(svg)
        root = ElementTree.fromstring(self.svg)
        viewbox = root.attrib.get("viewBox", "").split()
        if len(viewbox) == 4:
            self.x0, self.y0, self.svg_width, self.svg_height = map(float, viewbox)
        else:
            self.x0 = self.y0 = 0.0
            self.svg_width = _length(root.attrib.get("width"), 300.0)
            self.svg_height = _length(root.attrib.get("height"), 150.0)
        self.natural_width = width or self.svg_width * 72.0 / 96.0
        self.natural_height = height or self.svg_height * 72.0 / 96.0
        self._elements = [element for element in root.iter() if element.tag.rsplit("}", 1)[-1] == "path" and element.attrib.get("d")]

    def measure(self, renderer, width: float | None = None, height: float | None = None) -> Size:
        return _fit_size(self.natural_width, self.natural_height, width, height, "contain")

    def draw(self, ax, bbox: Bbox, *, fit: str = "contain") -> list[Artist]:
        try:
            from svgpath2mpl import parse_path
        except ImportError as exc:
            raise ImportError("SVGContent requires mpl-timeline[rdkit] or svgpath2mpl") from exc
        target = _fit_bbox(bbox, self.svg_width, self.svg_height, fit)
        transform = (
            Affine2D()
            .translate(-self.x0, -self.y0)
            .scale(target.width / self.svg_width, -target.height / self.svg_height)
            .translate(target.x0, target.y1)
            + ax.figure.dpi_scale_trans
        )
        artists: list[Artist] = []
        for element in self._elements:
            style = _style(element)
            fill = style.get("fill", "none")
            stroke = style.get("stroke", "none")
            patch = PathPatch(
                parse_path(element.attrib["d"]),
                transform=transform,
                facecolor="none" if fill == "none" else fill,
                edgecolor="none" if stroke == "none" else stroke,
                linewidth=_length(style.get("stroke-width"), 1.0) * target.width / self.svg_width * 72.0,
                alpha=float(style.get("opacity", "1")),
                clip_on=(fit == "cover"),
                zorder=3,
            )
            ax.add_artist(patch)
            artists.append(patch)
        return artists

    def ports(self, ax, bbox: Bbox, *, edge: str = "left") -> list[tuple[float, float]]:
        return [(bbox.x0 if edge == "left" else bbox.x1, bbox.y0 + bbox.height / 2)]
