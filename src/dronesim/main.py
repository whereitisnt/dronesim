import argparse
from math import floor

import pygame

from .utils import positive_integer_value
from .view import ViewTransform

MOVEMENT_KEYS = {
    pygame.K_LEFT: (-1, 0),
    pygame.K_RIGHT: (1, 0),
    pygame.K_UP: (0, -1),
    pygame.K_DOWN: (0, 1),
}

# Colors
BACKGROUND_COLOR = pygame.Color("#191C23")
GRID_COLOR = pygame.Color("#414650")
CURSOR_COLOR = pygame.Color("#3C96F0")
CURSOR_BORDER_COLOR = pygame.Color("#B4DCFF")


class World:
    def __init__(self, height, width):
        if not positive_integer_value(height) or not positive_integer_value(width):
            raise ValueError("Dimensions must be positive integers")

        self.height = int(height)
        self.width = int(width)

    def contains(self, position):
        x, y = position
        return 0 <= x < self.width and 0 <= y < self.height


def _screen_point(view, x, y):
    # Round half-pixels in the same direction so adjacent cells stay aligned.
    px, py = view.world_to_screen((x, y))
    return floor(px + 0.5), floor(py + 0.5)


def cell_rect(x, y, view):
    left, top = _screen_point(view, x, y)
    right, bottom = _screen_point(view, x + 1, y + 1)
    return pygame.Rect(left, top, right - left, bottom - top)


def positive_integer_argument(value):
    """Parse integer text without truncating numeric inputs from direct callers."""
    message = "Must be a positive integer"
    if isinstance(value, (str, bytes, bytearray)):
        try:
            number = int(value)
        except (TypeError, ValueError, OverflowError) as error:
            raise argparse.ArgumentTypeError(message) from error
        if number > 0:
            return number
    elif positive_integer_value(value):
        return int(value)

    raise argparse.ArgumentTypeError(message)


def parse_args(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--width", type=positive_integer_argument, default=10)
    parser.add_argument("--height", type=positive_integer_argument, default=10)
    parser.add_argument("--cell-side", type=positive_integer_argument, default=32)
    parser.add_argument(
        "--viewport-width",
        type=positive_integer_argument,
        help="Window width in pixels (default: grid width in pixels)",
    )
    parser.add_argument(
        "--viewport-height",
        type=positive_integer_argument,
        help="Window height in pixels (default: grid height in pixels)",
    )
    return parser.parse_args(argv)


def draw_grid(screen, view):
    width, height = view.world_size
    left, top = _screen_point(view, 0, 0)
    right, bottom = _screen_point(view, width, height)
    # Pygame includes both line endpoints. Keep the border inside the grid.
    pygame.draw.rect(screen, GRID_COLOR, (left, top, right - left, bottom - top), 1)
    for x in range(1, width):
        px, _ = _screen_point(view, x, 0)
        pygame.draw.line(screen, GRID_COLOR, (px, top), (px, bottom - 1))

    for y in range(1, height):
        _, py = _screen_point(view, 0, y)
        pygame.draw.line(screen, GRID_COLOR, (left, py), (right - 1, py))


def main():
    args = parse_args()
    world = World(height=args.height, width=args.width)
    viewport_width = args.viewport_width or world.width * args.cell_side
    viewport_height = args.viewport_height or world.height * args.cell_side

    pygame.display.init()

    screen = pygame.display.set_mode(
        (viewport_width, viewport_height), pygame.RESIZABLE
    )
    view = ViewTransform(
        world.width, world.height, *screen.get_size(), scale=args.cell_side
    )
    pygame.display.set_caption("DroneSim")

    clock = pygame.Clock()
    cursor = (0, 0)

    try:
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return

                if event.type in (pygame.WINDOWSIZECHANGED, pygame.VIDEORESIZE):
                    width, height = screen.get_size()
                    if width > 0 and height > 0:
                        view.resize(width, height)
                    continue

                if event.type != pygame.KEYDOWN:
                    continue

                direction = MOVEMENT_KEYS.get(event.key)
                if direction is None:
                    continue

                # Calculate the new position
                x, y = cursor
                dx, dy = direction
                candidate_position = (x + dx, y + dy)

                # Set cursor to new location if valid
                if world.contains(candidate_position):
                    cursor = candidate_position

            screen.fill(BACKGROUND_COLOR)

            draw_grid(screen, view)

            # Highlight cursor cell
            x, y = cursor
            rect = cell_rect(x, y, view)

            pygame.draw.rect(screen, CURSOR_COLOR, rect)
            pygame.draw.rect(screen, CURSOR_BORDER_COLOR, rect, 2)

            pygame.display.flip()
            clock.tick_busy_loop(60)

    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
