# Architecture

Dronesim is a Python grid viewer built with Pygame. The
[`dronesim` command](../pyproject.toml) calls [`main()`](../src/dronesim/main.py#L88)
through the [package entry point](../src/dronesim/__init__.py).

## World and cursor

[`World`](../src/dronesim/main.py#L23) stores only the grid width and height
as positive integer cell counts. Its constructor validates both inputs, raises
`ValueError` for invalid dimensions, and converts accepted values to integers.
[`World.contains()`](../src/dronesim/main.py#L31) checks the half-open bounds
`0 <= x < width` and `0 <= y < height` without checking coordinate types.

The [application loop](../src/dronesim/main.py#L105) stores the cursor separately.
It starts at the top-left cell `(0, 0)`. Each arrow-key press proposes a
one-cell move, with x increasing right and y increasing down. The cursor moves
only if the candidate cell is inside the world. The viewport does not constrain
movement, so the cursor can move off screen.

## Configuration and validation

[`parse_args()`](../src/dronesim/main.py#L55) accepts five positive-integer
options. [`main()`](../src/dronesim/main.py#L88) resolves each omitted viewport
dimension independently before creating the resizable window.

| Option | Unit | Default |
| --- | --- | --- |
| `--width` | columns | 10 |
| `--height` | rows | 10 |
| `--cell-side` | pixels per cell | 32 |
| `--viewport-width` | pixels | width × cell side |
| `--viewport-height` | pixels | height × cell side |

[`positive_integer_argument()`](../src/dronesim/main.py#L48) returns an integer
or raises `argparse.ArgumentTypeError`. It shares
[`positive_integer_value()`](../src/dronesim/utils.py#L23) with the world and
view dimension checks. The validator accepts integer text such as `"3"` and
whole-valued numbers such as `3.0`, but rejects `"3.0"`, fractions, booleans,
and nonpositive values. [`number_like()`](../src/dronesim/utils.py#L5) checks
numeric conversion support; [`finite_number_value()`](../src/dronesim/utils.py#L12)
checks whether a number fits in a finite float.

## View transform

The viewer creates a [`ViewTransform`](../src/dronesim/view.py#L33) from the
grid dimensions, the actual display surface size, and a single fixed scale in
pixels per cell. The transform exposes read-only properties and stores no
reference to the world or cursor.

[`resize()`](../src/dronesim/view.py#L76) recalculates margins and scroll
limits independently for each axis. If the grid fits, it is centered and the
offset is zero. Otherwise the margin is zero and the maximum offset in cells
is the grid extent minus the viewport extent divided by the scale.
[`scroll_to()`](../src/dronesim/view.py#L87) clamps fractional offsets to the
available range. Resizing retains existing offsets within those limits.

[`world_to_screen()`](../src/dronesim/view.py#L95) subtracts the scroll offset
in cells, multiplies by the scale, and adds the margin in pixels.
[`screen_to_world()`](../src/dronesim/view.py#L102) reverses that calculation
without snapping or clamping. Points in empty margins map outside the grid.

## Rendering and resizing

On [window size changes](../src/dronesim/main.py#L113), the viewer passes the
display surface's new size to the transform if both dimensions are positive.
The scale, world dimensions, and cursor cell stay fixed. The viewer starts
with zero scroll offsets and has no input binding for scrolling. Pygame clips
overflowing content to the display surface.

[`draw_grid()`](../src/dronesim/main.py#L73) and
[`cell_rect()`](../src/dronesim/main.py#L42) use the same
[`_screen_point()`](../src/dronesim/main.py#L36) conversion. It rounds each
transformed boundary with `floor(pixel + 0.5)`. The grid border stays inside
the grid, and the cursor rectangle uses two opposite cell corners.

Each frame clears the background, draws the grid and cursor, and updates the
display. [`clock.tick_busy_loop(60)`](../src/dronesim/main.py#L147) targets
60 FPS. Elapsed frame time does not drive movement. Closing the window exits
the loop and calls `pygame.quit()`.
