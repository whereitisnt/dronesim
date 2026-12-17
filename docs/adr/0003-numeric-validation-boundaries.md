# ADR-003: Separate input parsing from numeric validation

## Status

Implemented. The consolidated public interfaces are pending developer review.

## Problem and context

The CLI receives `--width 3` as text. The world needs a positive integer
cell count. The original shared integer validator accepted text, so the
world constructor and viewport resize operation also accepted CLI syntax.
For example, `"3"` passed the integer check but failed `number_like()`.

Boolean checks also discarded the converted number. A caller needing that
number had to convert the same input again. For a custom numeric type,
that could run user-defined conversion code twice.

## Decision

**Parse external input where it enters the application.** The
[CLI adapter](../../src/dronesim/main.py#L44) parses integer text once,
validates the result and reports invalid input as `argparse.ArgumentTypeError`.
Keep the existing syntax and defaults for all five options. For example,
`" +3 "` yields `3`, while `"3.0"` remains invalid. For direct calls with
non-text values, pass the original input to the numeric check. Converting
it first would turn both `True` and `1.5` into `1`.

**Validate numeric properties independently of input syntax.** Numeric
validators reject `str`, `bytes`, `bytearray` and booleans. Keep numeric
conversion support, finite float range and positive integrality distinct.
A positive integer such as `10**400` need not fit in a float. A finite
scroll offset such as `1.5` need not be an integer.

**Return the validated number.** Each scalar normalizer returns `None` on
failure. Callers reuse the result instead of converting the input again.

- [`positive_integer()`](../../src/dronesim/utils.py#L29) returns an `int`.
  It checks ordinary integers directly and compares other eligible numbers
  with their integer conversion to reject truncation. For example, `3.0`,
  `Decimal("3")` and `Fraction(6, 2)` all normalize to `3`.
- [`finite_number()`](../../src/dronesim/utils.py#L14) returns a finite
  `float`. The view requires a positive scale but allows zero and negative
  offsets as inputs to clamping. Check for `None` explicitly: `0.0` is valid.

The [world](../../src/dronesim/main.py#L23) and [view](../../src/dronesim/view.py#L23)
each validate their dimensions through
[`normalize_dimensions()`](../../src/dronesim/utils.py#L43), even when
called without the CLI. It returns `(width, height)` or raises `ValueError`.

**Keep additional constraints with the consumer that needs them.** A limit
on viewport pixels should not restrict world cell counts. Compose small,
reusable checks. Prefer short-circuit evaluation where it avoids unnecessary
work without compromising readability. Prefer inheritance when types share
substantial behavior and one can substitute for the other. Sharing a
dimension check alone does not make the world and view interchangeable.

## Alternatives considered

- **Parse text in the integer validator.** This makes every dimension
  consumer accept the CLI's text formats.
- **Parse text in all numeric validators.** This would extend text handling
  to scale and scroll offsets. A successful boolean check would still leave
  the caller with the original string.
- **Require built-in integers for dimensions.** This simplifies validation
  but rejects whole-valued numbers that can be normalized without loss.
- **Provide separate boolean wrappers.** This creates two interfaces
  for each rule. Callers that only need a yes/no
  answer can test the normalized result with `is not None`.

## Consequences

- `number_like()` checks conversion support, not whether a particular value
  is valid. Callers that need a number use the appropriate normalizer.
- Passing integer text as a dimension to `World`, `ViewTransform` or
  `resize()` raises `ValueError`. Parse text at the input boundary.
- Preserve constructor argument order and the previous view state on a
  failed resize. Application startup and Pygame resize events already supply
  numbers. Bounds checks, coordinate conversion and rendering are unchanged.
- Under [ADR-002](0002-world-geometry-and-viewport-rendering.md), future
  scrollbar controls can pass fractional offsets to the view for clamping.
  Future metres-per-cell input needs a positive finite number, not the
  integer rule used for cell counts. See the
  [architecture](../architecture.md#configuration-and-validation) for the
  current input contracts.

## Performance and verification

Check ordinary integers directly, excluding booleans. Avoid repeated
conversions within a check, per-call validator construction and new work in
the frame loop. Compare affected operations against baseline timings under
the same conditions. Retain a repeatable slowdown only if an agreed
requirement makes it necessary. No performance improvement is assumed.

Verify the [CLI, validator and world contracts](../../tests/test_main.py)
and [view behavior](../../tests/test_view.py) separately and together.
Use unequal dimensions to catch swapped axes. Check that the CLI accepts
integer text which direct dimension calls reject. Count conversions of
dimensions, scale and offsets, and verify that failed updates leave the
viewport and scroll state intact.

## Conditions for reconsideration

Reconsider if a public Python interface needs to accept text directly, if
world and viewport dimensions no longer share the same numeric rules, or
if measured costs make the shared checks unsuitable.
