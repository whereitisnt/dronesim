# ADR-002: Separation of World Geometry and Viewport Rendering

## Status

Approved design direction; partially implemented. The viewer uses a fixed-scale
transform for grid and cursor rendering and handles window resizing. The
transform supports bounded offsets, but the viewer has no scrolling controls.
Physical cell size is not implemented. See [Architecture](../architecture.md)
for the current implementation. This record does not authorize further work.

## Problem and context

The original viewer sized its window from cell counts and a pixel cell size
and drew the grid directly in pixels. It had no independent view transform or
physical cell scale. The world needs a physical geometry that stays fixed as
the view changes, while a viewport can display and navigate a world of any
aspect ratio.

## Requirements and constraints

- The rectangular grid bounds the world. Width and height are cell counts.
- Physical cell size is specified in metres per cell; physical world dimensions
  are derived from cell counts and that size. Phenomena and spatial calculations
  use physical world coordinates.
- World geometry and simulation state are independent of viewport dimensions,
  resolution, and aspect ratio. Rendering changes do not modify world geometry,
  simulation state, or cursor position.
- The physical origin is at the top left, with x increasing right and y down.
- Preserve the region-based spatial decision in [ADR-001](0001-region-based-world.md).

## Alternatives considered

- **Couple world geometry to pixels or viewport dimensions:** not selected;
  changes to the view could change simulation geometry.
- **Scale each screen axis independently:** not selected; it distorts the
  world's aspect ratio.
- **Automatically fit the entire world on every resize:** not selected for the
  current scope; it prevents overflow instead of allowing a smaller window to
  show a scrollable portion of the world.
- **Uniform transform with fixed display scale and bounded scrolling:**
  selected; it separates geometry from presentation and permits navigation
  when the rendered world exceeds the viewport.
- **Zoom with anchored offsets:** previously considered; deferred entirely for
  now, including mathematical zoom, anchoring, controls, and zoom limits.

## Approved decision

Rendering uses a renderer-owned coordinate transformation with uniform scaling
to preserve world aspect ratio. Resizing preserves the display scale rather
than automatically fitting the world to the viewport. On each axis where the
rendered world fits, it is centered and unused space remains empty. On each
axis where it exceeds the viewport, scrolling permits access to the entire
world without moving beyond its boundaries.

Scroll offsets use world-coordinate units, initially cell-coordinate units and,
after physical scale is introduced, physical world units. Offsets are clamped
to the valid scroll range when the viewport changes. Zooming is disabled for
the current scope. Earlier zoom proposals, including viewport-center anchoring
and the 75% maximum cell-size rule, are deferred and do not constrain the
fixed display scale.

Scrollbars are visible only when scrolling is possible on the corresponding
axis and the mouse is at the appropriate viewport edge: bottom for horizontal
scrolling and right for vertical scrolling. They overlay the viewport contents
at 50% opacity and reserve no layout space. Showing or hiding scrollbars does
not change viewport dimensions, display scale, or centering.

The grid bounds the world independently of the viewport. Width and height are
cell counts; physical dimensions are derived from them and metres per cell.
Physical coordinates are used for phenomena and spatial calculations. Changes
to rendering do not alter world geometry, simulation state, or cursor position.

## Rationale and optimization objectives

The stated objectives are stable simulation geometry across viewport changes,
undistorted rendering, and access to the full world through a smaller viewport.
Overlay scrollbars avoid reducing the area available to display the world.
Expressing offsets in world units gives them a meaning independent of pixel
scale. These are design objectives, not measured performance results. No
further developer rationale for approval is recorded.

## Accepted disadvantages and limitations

- A transform, inverse conversion, and scroll bounds add view logic and require
  numerical and rendering tests.
- A smaller viewport displays less of the world at the fixed scale and can
  require scrolling. Zoom is unavailable in the current scope.
- Visible overlay scrollbars partially obscure underlying content and are
  discoverable through the mouse reaching an edge.
- Pixel rounding and very small rendered cells can limit visual fidelity.

## Assumptions and risks

- Cell indices remain useful for the current grid and cursor; physical world
  coordinates are distinct from integer cell indices.
- Scrolling and coordinate conversion require a usable viewport; invalid or
  extremely small sizes need implementation rules.
- This refines ADR-001's assumption that initial simulation coordinates are
  discrete; it does not select region geometry, spatial indexes, or effect
  calculations. The exact mapping of future phenomena to cells remains open.
- The viewer's display scale, viewport defaults, and pixel rounding are
  implementation details. Edge activation distance, scrollbar dragging and
  visibility during a drag, and minimum usable size for the controls remain
  open. Zoom-related decisions are deferred.

## Conditions for reconsideration

Reconsider if simulation or visualization requirements change, if experience
shows the model cannot express required geometry or navigation, or if measured
results show it fails project needs. Reconsideration requires developer
approval.
