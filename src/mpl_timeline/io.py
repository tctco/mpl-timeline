"""Publication-oriented export helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable


def savefig(
    figure,
    path,
    *,
    formats: Iterable[str] = ("svg", "pdf", "png"),
    dpi: int = 300,
    bbox_inches=None,
    **kwargs,
) -> list[Path]:
    """Save one figure to multiple formats and return the created paths.

    ``bbox_inches`` defaults to ``None`` because timeline nodes use physical
    figure coordinates. Pass ``"tight"`` explicitly when a changing canvas
    extent is desired.
    """
    base = Path(path)
    if base.suffix:
        base = base.with_suffix("")
    options = {"bbox_inches": bbox_inches, "facecolor": "white", **kwargs}
    outputs = []
    for extension in formats:
        output = base.with_suffix(f".{extension.lstrip('.')}")
        output.parent.mkdir(parents=True, exist_ok=True)
        figure.savefig(output, dpi=dpi if extension.lower() in {"png", "tif", "tiff"} else None, **options)
        outputs.append(output)
    return outputs
