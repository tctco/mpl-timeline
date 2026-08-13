"""Theme objects and Matplotlib style helpers."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from typing import Iterator, Mapping

import matplotlib as mpl


@dataclass(frozen=True)
class Theme:
    """Visual defaults independent of node data and layout."""

    ink: str = "#26343D"
    muted: str = "#52636D"
    baseline: str = "#8D989E"
    background: str = "white"
    font_family: str = "Arial"
    font_size: float = 7.5
    title_size: float = 7.5
    title_weight: str = "normal"
    line_width: float = 0.9
    marker_size: float = 5.5
    marker_edge_width: float = 0.8
    palette: Mapping[str, str] = field(default_factory=dict)
    fallback_color: str = "#3D7893"

    def evolve(self, **changes) -> "Theme":
        """Return a modified copy, similar to a seaborn theme override."""
        return replace(self, **changes)

    def color_for(self, category: str | None) -> str:
        return self.palette.get(category, self.fallback_color)


PAPER = Theme()


def rc_params(theme: Theme = PAPER) -> dict[str, object]:
    """Return publication-friendly rc parameters without mutating globals."""
    return {
        "font.family": theme.font_family,
        "font.sans-serif": [theme.font_family, "Liberation Sans", "DejaVu Sans", "sans-serif"],
        "font.size": theme.font_size,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "axes.grid": False,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "savefig.facecolor": theme.background,
    }


@contextmanager
def plotting_context(theme: Theme = PAPER, rc: Mapping[str, object] | None = None) -> Iterator[None]:
    """Temporarily apply a timeline theme."""
    values = rc_params(theme)
    if rc:
        values.update(rc)
    with mpl.rc_context(values):
        yield


def set_theme(theme: Theme = PAPER, rc: Mapping[str, object] | None = None) -> None:
    """Set process-wide defaults explicitly, mirroring ``seaborn.set_theme``."""
    values = rc_params(theme)
    if rc:
        values.update(rc)
    mpl.rcParams.update(values)
