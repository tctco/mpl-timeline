# Changelog

## 0.4.0

- Make aligned fan-out leaders the default for title-free multiline text:
  elbows share one x-coordinate, horizontal lengths are equal, and diagonal
  slopes vary by row.
- Add explicit `leader_mode="fanout"` and return every elbow, connection, and
  row content box through `NodeArtists`.
- Measure fan-out rows independently during collision detection, removing
  excess whitespace caused by treating every row as the longest row.
- Add hard `axis_margin` and elastic `preferred_axis_margin` controls. Layout
  reclaims inner whitespace when outer content approaches the axes boundary,
  but never moves content through the hard baseline margin.
- Replace the patient-history demonstration data with a fixed-seed synthetic
  generator and remove participant and cohort identifiers from the example.
- Preserve `leader_mode="elbow"` for one-card text and
  `leader_mode="aggregate"` as an opt-in trunk-and-branches strategy.
- Rebuild the patient-history example around the independent-leader default.

## 0.3.0

- Define each node as one measured rectangle containing title and content
  zones.
- Connect the terminal horizontal leader to the midpoint of the complete
  rectangle side.
- Replace stepped minimum-conflict search with deterministic analytic nesting.
- Rename `leader_tail` to `horizontal_length` and guarantee that exact length
  for every node.
- Add `horizontal_direction="auto"`: right-leaning diagonals continue right;
  left-leaning diagonals continue left.
- Preserve explicit `"right"` and `"left"` overrides for uniform-direction
  layouts.
- Keep fan-out branches inside the rectangle boundary after one midpoint entry.
- Report geometrically impossible leader/content crossings.
- Expose title/content rectangles and leader geometry in `NodeArtists`.
- Add geometry-invariant and DPI-independence tests.
- Keep the chemistry example on one explicit right-leaning convention; reserve
  left lean for users who request it through the configurable API.

## 0.2.0

- Replace the tracer-specific plotting script with the generic
  `mpl_timeline` model, content, layout, rendering, theme, and adapter layers.
