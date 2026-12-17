"""Fixed-scale conversion between grid coordinates and viewport-local pixels."""

from math import isfinite

from .utils import finite_number, normalize_dimensions


def _axis_layout(cells, pixels, scale):
    """Return the centering margin in pixels and scroll limit in cells."""
    try:
        rendered = cells * scale
        visible = pixels / scale
    except OverflowError as error:
        raise ValueError("View dimensions exceed floating-point range") from error
    if not isfinite(rendered) or not isfinite(visible):
        raise ValueError("View dimensions exceed floating-point range")

    if rendered <= pixels:
        return (pixels - rendered) / 2, 0.0
    return 0.0, max(0.0, cells - visible)


class ViewTransform:
    """Map cell coordinates to pixels without owning world or cursor state."""

    __slots__ = (
        "__margin",
        "__max_scroll_offset",
        "__scale",
        "__scroll_offset",
        "__viewport_size",
        "__world_size",
    )

    def __init__(
        self, world_width, world_height, viewport_width, viewport_height, scale
    ):
        self.__world_size = normalize_dimensions(world_width, world_height)
        scale = finite_number(scale)
        if scale is None:
            raise ValueError("Expected a finite number")
        if scale <= 0:
            raise ValueError("Scale must be positive")
        self.__scale = scale
        self.__scroll_offset = (0.0, 0.0)
        self.resize(viewport_width, viewport_height)

    @property
    def world_size(self):
        return self.__world_size

    @property
    def viewport_size(self):
        return self.__viewport_size

    @property
    def scale(self):
        """Pixels per cell, shared by both axes."""
        return self.__scale

    @property
    def scroll_offset(self):
        return self.__scroll_offset

    @property
    def max_scroll_offset(self):
        return self.__max_scroll_offset

    def resize(self, width, height):
        """Change viewport size in pixels, preserving scale and valid offsets."""
        viewport_size = normalize_dimensions(width, height)
        width, height = viewport_size
        margin_x, max_x = _axis_layout(self.__world_size[0], width, self.__scale)
        margin_y, max_y = _axis_layout(self.__world_size[1], height, self.__scale)

        self.__viewport_size = viewport_size
        self.__margin = (margin_x, margin_y)
        self.__max_scroll_offset = (max_x, max_y)
        self.scroll_to(*self.__scroll_offset)

    def scroll_to(self, x, y):
        """Set absolute offsets in cells, clamping each axis to its scroll range."""
        if (x := finite_number(x)) is None or (y := finite_number(y)) is None:
            raise ValueError("Expected a finite number")
        max_x, max_y = self.__max_scroll_offset
        self.__scroll_offset = (
            min(max(x, 0.0), max_x),
            min(max(y, 0.0), max_y),
        )

    def world_to_screen(self, position):
        """Convert a grid point to viewport pixels without rounding."""
        x, y = position
        dx, dy = self.__scroll_offset
        left, top = self.__margin
        return (x - dx) * self.__scale + left, (y - dy) * self.__scale + top

    def screen_to_world(self, position):
        """Return fractional grid coordinates, including points outside the grid."""
        x, y = position
        dx, dy = self.__scroll_offset
        left, top = self.__margin
        return (x - left) / self.__scale + dx, (y - top) / self.__scale + dy
