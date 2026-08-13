# Architecture

## Why the original abstraction was replaced

The initial implementation parameterized one chemical-tracer figure. It loaded
a plotting script dynamically, replaced module globals, and exposed a record
whose required fields included SMILES. Layout, molecular rendering, artist
creation, and export were coupled. This made composition with Matplotlib axes,
custom content, testing, and independent evolution of layout difficult.

The current package treats a timeline as five orthogonal layers:

1. **Model:** `Node`, `Timeline`, and `Layout` contain declarative intent.
2. **Content:** the `Content` protocol measures and draws title-independent
   payloads.
3. **Layout:** renderer-aware measurement and collision avoidance produce
   placements in physical display space.
4. **Rendering:** `timelineplot` translates placements into ordinary Matplotlib
   artists and returns stable handles.
5. **Adapters:** optional packages such as RDKit translate domain objects into
   core content primitives.

Dependencies point inward: adapters may depend on core content, but the core
never imports an adapter.

## Coordinate contract

- `Node.x` uses Matplotlib data units, including date and categorical unit
  conversion.
- `Layout.baseline` uses axes-fraction y coordinates.
- Node dimensions and layout distances use points.
- Content draw boxes and final artists use figure inches through
  `Figure.dpi_scale_trans`.

This separation makes physical card size independent of x-axis limits and
export DPI while keeping anchors attached to data.

## Rectangle and leader invariants

Each measured node is one rectangle composed vertically of padding, title
zone, title/content gap, content zone, and padding. Natural sizing uses the
maximum zone width and the sum of zone heights; explicit width/height
constraints are applied to that complete rectangle.

The leader geometry obeys these invariants:

1. The diagonal angle is measured from the horizontal axis.
2. Every terminal horizontal segment has exactly
   `Layout.horizontal_length` points.
3. The terminal point is the midpoint of the complete rectangle's side.
4. `horizontal_direction="auto"` follows the node lean: right/right or
   left/left. Explicit left/right values are supported as overrides.
5. Nodes are processed near-to-far. Right-leaning groups process rightmost
   anchors first; left-leaning groups process leftmost anchors first.
6. A conflicting outer rectangle receives an analytic lower bound from the
   preceding rectangle's far edge, its own half-height, and collision padding.
7. A leader/content crossing that cannot be removed by vertical nesting is an
   error, not a minimum-conflict fallback.

Axis clearance has a hard and an elastic component. Initial placement targets
`preferred_axis_margin`. After collision nesting, each side is checked against
the axes bounds. If the outer edge overflows, all placements on that side move
toward the baseline by the same amount, preserving their relative spacing and
collision solution. The shift is capped by `axis_margin`; remaining overflow
is reported rather than violating the protected baseline band.

In `auto` mode, title-free multiline text becomes a group of independently
measured row rectangles. Every row receives a complete leader from the common
timeline anchor. All elbow x-coordinates align and all terminal segments share
the configured length and direction. Diagonal slopes vary because each row has
a different y-coordinate; `leader_angle` determines the shared elbow x from
the group centre. The union of all row rectangles participates in collision
detection. A title/content card, a single text line, or non-text content remains
a single elbow node.

Fan-out row rectangles preserve their individual measured widths. Collision
tests operate on those occupied row rectangles rather than on a rectangular
envelope expanded to the longest line. This avoids false collisions and excess
axis-to-content whitespace while still using the union for axes containment.

The older aggregate trunk is retained as an explicit strategy. Its external
leader enters the complete rectangle at its midpoint; internal branches remain
on that rectangle boundary and connect to content ports.

## Extension contract

Third-party content implements:

```python
measure(renderer, width=None, height=None) -> Size
draw(ax, bbox, fit="contain") -> list[Artist]
```

`bbox` is expressed in figure inches. Content that supports aggregate leaders may
also implement:

```python
ports(ax, bbox, edge="left") -> list[tuple[float, float]]
```

This protocol intentionally avoids inheritance and registration. A content
object can live in any downstream package.

## Public API policy

Only names re-exported from `mpl_timeline.__init__` are public. Internal layout
dataclasses and helper functions may change between minor alpha releases.
Rendered results expose Matplotlib artists instead of proxy style objects, so
users retain the complete Matplotlib customization surface.

## Known next steps before a stable 1.0

- Add an optional global optimization layout for unusually dense timelines.
- Add curved and bracket leader strategies through a connector protocol.
- Add datetime-focused examples and property-based layout tests.
- Define a deprecation policy and semantic-versioning guarantees.
- Benchmark layout on hundreds of nodes and document performance limits.
