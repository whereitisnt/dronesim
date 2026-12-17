# Architecture

Dronesim is a Python grid viewer built with Pygame. The
[`dronesim` command](../pyproject.toml) calls [`main()`](../src/dronesim/main.py#L92)
through the [package entry point](../src/dronesim/__init__.py).

## World and cursor

[`World`](../src/dronesim/main.py#L23) stores only the grid width and height
as positive integer cell counts. Its constructor validates both inputs, raises
`ValueError` for invalid dimensions, and converts accepted values to integers.
[`World.contains()`](../src/dronesim/main.py#L27) checks the half-open bounds
`0 <= x < width` and `0 <= y < height` without checking coordinate types.

The [application loop](../src/dronesim/main.py#L109) stores the cursor separately.
It starts at the top-left cell `(0, 0)`. Each arrow-key press proposes a
one-cell move, with x increasing right and y increasing down. The cursor moves
only if the candidate cell is inside the world. The viewport does not constrain
movement, so the cursor can move off screen.

## Configuration and validation

[`parse_args()`](../src/dronesim/main.py#L59) accepts five positive-integer
options. [`main()`](../src/dronesim/main.py#L92) resolves each omitted viewport
dimension independently before creating the resizable window.

| Option | Unit | Default |
| --- | --- | --- |
| `--width` | columns | 10 |
| `--height` | rows | 10 |
| `--cell-side` | pixels per cell | 32 |
| `--viewport-width` | pixels | width × cell side |
| `--viewport-height` | pixels | height × cell side |

Only the [CLI adapter](../src/dronesim/main.py#L44) parses integer text.
It accepts `" +3 "` but not `"3.0"`, and returns an integer or raises
`argparse.ArgumentTypeError`. Direct numeric inputs are checked before any
lossy conversion. See [ADR-003](adr/0003-numeric-validation-boundaries.md).

[`number_like()`](../src/dronesim/utils.py#L7) checks for numeric conversion
support. The two scalar normalizers reject text and booleans. They return
the normalized number on success and `None` on failure:

- [`positive_integer()`](../src/dronesim/utils.py#L29) accepts positive whole
  numbers, including `3.0`, without truncating fractions or requiring a float.
- [`finite_number()`](../src/dronesim/utils.py#L14) returns a finite `float`.
  Zero is valid, so callers check `is None` rather than testing truthiness.

The world and view both use
[`normalize_dimensions(width, height)`](../src/dronesim/utils.py#L43).
It returns two positive integers in that order or raises `ValueError`.
The world constructor takes `(height, width)`; the view takes width first.

## View transform

The viewer creates a [`ViewTransform`](../src/dronesim/view.py#L23) from the
grid dimensions, the actual display surface size, and a single fixed scale in
pixels per cell. The view requires a positive finite scale and finite scroll
offsets. It raises `ValueError` for invalid inputs or layout calculations
outside the finite float range. Failed resizes and scroll requests leave
the previous view intact. The transform exposes read-only properties and
stores no reference to the world or cursor.

[`resize()`](../src/dronesim/view.py#L69) recalculates margins and scroll
limits independently for each axis. If the grid fits, it is centered and the
offset is zero. Otherwise the margin is zero and the maximum offset in cells
is the grid extent minus the viewport extent divided by the scale.
[`scroll_to()`](../src/dronesim/view.py#L81) clamps fractional offsets to the
available range. Resizing retains existing offsets within those limits.

[`world_to_screen()`](../src/dronesim/view.py#L91) subtracts the scroll offset
in cells, multiplies by the scale, and adds the margin in pixels.
[`screen_to_world()`](../src/dronesim/view.py#L98) reverses that calculation
without snapping or clamping. Points in empty margins map outside the grid.

## Rendering and resizing

On [window size changes](../src/dronesim/main.py#L117), the viewer passes the
display surface's new size to the transform if both dimensions are positive.
The scale, world dimensions, and cursor cell stay fixed. The viewer starts
with zero scroll offsets and has no input binding for scrolling. Pygame clips
overflowing content to the display surface.

[`draw_grid()`](../src/dronesim/main.py#L77) and
[`cell_rect()`](../src/dronesim/main.py#L38) use the same
[`_screen_point()`](../src/dronesim/main.py#L32) conversion. It rounds each
transformed boundary with `floor(pixel + 0.5)`. The grid border stays inside
the grid, and the cursor rectangle uses two opposite cell corners.

Each frame clears the background, draws the grid and cursor, and updates the
display. [`clock.tick_busy_loop(60)`](../src/dronesim/main.py#L151) targets
60 FPS. Elapsed frame time does not drive movement. Closing the window exits
the loop and calls `pygame.quit()`.
