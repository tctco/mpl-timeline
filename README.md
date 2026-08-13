# mpl-timeline

Composable, collision-aware timelines that behave like normal Matplotlib.

`mpl-timeline` models every event as a point-anchored node with a title and
content. Content determines its natural size by default; `width` and `height`
can constrain the complete node in physical points. The core package has no
knowledge of chemistry, medicine, or any other application domain.

## Gallery

### Synthetic longitudinal clinical history

Reproducible synthetic data demonstrate aligned fan-out leaders, categorical
states, rich per-line text, collision-aware placement, and elastic axis margins.

![Synthetic longitudinal clinical history](docs/images/synthetic_patient_history.png)

### Amyloid PET tracer development timeline

RDKit-generated molecular structures enter the same generic layout engine as
vector content while every leader follows an explicit rightward convention.

![Amyloid PET tracer development timeline](docs/images/tracer_chemistry.png)

## Design principles

- **Matplotlib-native:** accepts `ax=` and returns the `Figure`, `Axes`, and all
  created artists.
- **Content-agnostic:** text, arrays, images, SVG paths, callbacks, and custom
  objects implementing the small `Content` protocol.
- **Physical layout:** typography, card sizes, connector geometry, and collision
  padding use points rather than timeline data units.
- **Measured rectangles:** every node is one measured rectangle containing a
  title zone and a content zone; the leader touches the midpoint of its side.
- **Deterministic leaders:** the diagonal follows a configured angle, terminal
  horizontal segments have one exact length, and analytic nesting moves only
  conflicting outer nodes farther from the axis.
- **Natural or explicit sizing:** leave `width` and `height` unset, constrain one
  dimension while preserving aspect ratio, or set both with
  `contain`/`cover`/`stretch` fitting.
- **Declarative or object-oriented:** use `timelineplot(data=...)` for tidy data,
  or compose `Node` objects with `Timeline`.
- **Fan-out by default:** multiline text without a separate title receives one
  complete leader per row. Their elbow x-coordinates align, terminal segments
  have equal length, and diagonal slopes vary naturally by row.
- **Extensible leaders:** ordinary elbow, aligned fan-out, and aggregate
  trunk-and-branches connectors share the same node model.
- **Stable export:** vector PDF/SVG output and DPI-independent layout.

## Installation

```bash
pip install mpl-timeline
```

Optional content adapters:

```bash
pip install "mpl-timeline[image]"
pip install "mpl-timeline[rdkit]"
```

For development:

```bash
uv venv
uv pip install -e ".[dev]"
pytest
```

## Tidy-data interface

```python
import matplotlib.pyplot as plt
from mpl_timeline import timelineplot

visits = {
    "year": [2014, 2016, 2019],
    "title": ["Baseline", "Follow-up", "Conversion"],
    "note": ["MMSE: 30", "MMSE: 27", "Diagnosis: AD"],
    "status": ["CN", "MCI", "AD"],
    "side": ["bottom", "top", "bottom"],
}

fig, ax = plt.subplots(figsize=(7, 3.5))
result = timelineplot(
    data=visits,
    x="year",
    title="title",
    content="note",
    hue="status",
    side="side",
    leader_mode="auto",
    palette={"CN": "#36A448", "MCI": "#177BA8", "AD": "#5A2A87"},
    ax=ax,
)

# Ordinary Matplotlib customization remains available.
result.by_id("0").marker.set_markersize(7)
```

String arguments name fields in mapping-like records. They can also be
callables, which makes the declarative API useful with dataclasses or domain
objects.

`leader_mode` is also a semantic mapping. Pass a column name or callable when
different records need `auto`, `fanout`, `elbow`, `aggregate`, or `none`.

## Natural and constrained node sizes

```python
from mpl_timeline import Node, Timeline

timeline = Timeline([
    # Natural width and height from the rendered title and content.
    Node(x=1, title="Auto", content="Natural sizing"),

    # Fixed width with natural wrapped height.
    Node(x=2, title="Wrapped", content="A longer paragraph", width=90),

    # Fixed content box with an explicit fit policy.
    Node(x=3, title="Fixed", content=my_content, width=120, height=70, fit="contain"),
])
result = timeline.plot(xlim=(0, 4))
```

Dimensions and layout distances are points. This keeps nodes the same physical
size when the x-axis range or export DPI changes.

## Leader geometry and nesting

```python
from mpl_timeline import Layout

layout = Layout(
    leader_angle=82,          # angle from the horizontal axis
    horizontal_length=10,    # points; identical for every node
    horizontal_direction="auto",
    axis_margin=8,            # hard content-free band around the axis
    preferred_axis_margin=14, # elastic target when space is available
    collision_padding=5,
)
```

With `horizontal_direction="auto"` (the default), a right-leaning diagonal has
a right-pointing horizontal segment and a left-leaning diagonal has a
left-pointing segment. Set `"right"` or `"left"` only when every node must be
forced to that direction.

The complete title/content rectangle is measured before placement. Its side
midpoint is the terminal connection point. The initial diagonal height is the
larger of `minimum_level` and the rectangle's half-height plus collision
padding. Conflicting nodes are then nested analytically:

- right-leaning group: rightmost nodes remain nearest the axis; nodes to their
  left move outward;
- left-leaning group: leftmost nodes remain nearest the axis; nodes to their
  right move outward.

The solver reports geometrically impossible leader/content crossings instead
of silently drawing through a node.

`axis_margin` and `preferred_axis_margin` are measured from the baseline to the
nearest edge of a node's complete occupied rectangle. The preferred value is
used first. If outer content would exceed the axes, every node on that side is
moved toward the baseline together, reclaiming otherwise empty inner space.
Compaction stops at `axis_margin`; content is never allowed into that hard
protected band. `minimum_level` remains an independent lower bound on the
leader's centre rise and can therefore request more clearance.

## Multiline and aggregate leaders

Multiline clinical observations use independent leaders automatically:

```python
Node(
    x=2014,
    content=[
        "PET Centiloid: 0.18",
        "MMSE: 30",
        TextLine("Diagnosis: CN", {"fontweight": "bold"}),
    ],
)
```

This is equivalent to `leader_mode="fanout"`. Every row is measured
independently and receives a full anchor-diagonal-horizontal path. All elbow
x-coordinates are identical and all terminal segments use the configured
horizontal length. Because rows terminate at different heights, their diagonal
slopes intentionally differ; `leader_angle` controls the group centre line.
Each row retains its own measured width for placement and collision detection,
so a short first observation can remain close to the axis even when a later
observation is much longer.
Use `leader_mode="elbow"` to keep multiline text in one card with one leader,
or `leader_mode="aggregate"` to request the older trunk-and-branches
presentation explicitly. Single-line text, SVG, image, callback, and RDKit
content continue to use one elbow leader under the default
`leader_mode="auto"`.

## Custom content

Implement two methods:

```python
class MyContent:
    def measure(self, renderer, width=None, height=None):
        return Size(width or 80, height or 40)  # points

    def draw(self, ax, bbox, *, fit="contain"):
        # bbox is in figure inches; draw using ax.figure.dpi_scale_trans.
        return [artist]
```

Implement an additional `ports(ax, bbox, edge=...)` method to use the explicit
`leader_mode="aggregate"`. Each returned point receives a branch from
the node's midpoint entry.

`CallbackContent` adapts one-off Matplotlib code without declaring a class.
`SVGContent` converts SVG paths into Matplotlib `PathPatch` artists, retaining
vector output.

## RDKit example

```python
from mpl_timeline import Node, timelineplot
from mpl_timeline.adapters.rdkit import MoleculeContent

nodes = [
    Node(
        x=2004,
        title="Pittsburgh compound B",
        content=MoleculeContent("CNC1=CC=CC=C1", width=110),
    )
]
timelineplot(nodes=nodes, xlim=(2000, 2010))
```

RDKit is an optional adapter. Molecular drawings are generated as SVG and
converted to vector paths; they are not raster screenshots embedded in the
final PDF.

## Examples

- `examples/patient_history.py`: clinical visit timeline with categorical
  markers, rich text, default aligned fan-out leaders, and reproducible
  synthetic data. It contains no real participant or cohort data.
- `examples/tracer_chemistry.py`: vector RDKit structures used as generic node
  content.

## API layers

- `Node`, `Timeline`, `Layout`: data and layout specification.
- `Content`, `TextContent`, `ImageContent`, `SVGContent`, `CallbackContent`:
  measurement and drawing primitives.
- `Theme`, `plotting_context`, `set_theme`: style without hidden global state.
- `timelineplot`: axes-level declarative renderer.
- `TimelinePlot`, `NodeArtists`: stable handles for post-render customization.
- `savefig`: consistent multi-format export.

## Status

The package is alpha software. The public abstractions are intentionally small,
but package naming, repository URLs, contributor metadata, and release policy
should be finalized before the first public PyPI release.
