import argparse
import contextlib
import io
import unittest
from decimal import Decimal
from fractions import Fraction

import pygame

from dronesim.main import (
    BACKGROUND_COLOR,
    GRID_COLOR,
    World,
    cell_rect,
    draw_grid,
    parse_args,
    positive_integer_argument,
)
from dronesim.utils import finite_number, number_like, positive_integer
from dronesim.view import ViewTransform


class CountingFloat(float):
    calls = 0

    def __int__(self):
        self.calls += 1
        return super().__int__()


class NumericValidationTests(unittest.TestCase):
    def test_numeric_support_is_independent_of_sign_and_finiteness(self):
        for value in (0, 0.0, -2, 1.5, Decimal("0.25"), Fraction(1, 2)):
            with self.subTest(value=value):
                self.assertIs(number_like(value), True)
                result = finite_number(value)
                self.assertIs(type(result), float)
                self.assertEqual(result, value)

        for value in (float("nan"), float("inf"), float("-inf"), 10**400):
            with self.subTest(value=value):
                self.assertIs(number_like(value), True)
                self.assertIsNone(finite_number(value))
        self.assertEqual(positive_integer(10**400), 10**400)

    def test_numeric_validators_reject_integer_text(self):
        for value in ("3", " +3 ", b"3", bytearray(b"3")):
            with self.subTest(value=value):
                self.assertIs(number_like(value), False)
                self.assertIsNone(finite_number(value))
                self.assertIsNone(positive_integer(value))

    def test_rejects_booleans_and_non_numeric_objects(self):
        for value in (True, False, None, [], object(), 3j):
            with self.subTest(value=value):
                self.assertIs(number_like(value), False)
                self.assertIsNone(finite_number(value))
                self.assertIsNone(positive_integer(value))


class PositiveIntegerTests(unittest.TestCase):
    def test_normalizes_positive_whole_values_across_input_types(self):
        valid_values = (
            1,
            3,
            3.0,
            Decimal(3),
            Fraction(6, 2),
            10**30 + 1,
        )

        for value in valid_values:
            with self.subTest(value=value):
                result = positive_integer(value)
                self.assertIs(type(result), int)
                self.assertEqual(result, value)

    def test_returns_none_for_invalid_values_without_raising(self):
        invalid_values = (
            0,
            -1,
            0.0,
            -1.0,
            1.5,
            True,
            False,
            "0",
            "-1",
            "1.5",
            "3.0",
            "",
            "bad",
            None,
            [],
            {},
            float("nan"),
            float("inf"),
            float("-inf"),
            Decimal("1.5"),
            Fraction(3, 2),
            complex(3, 0),
        )

        for value in invalid_values:
            with self.subTest(value=value):
                self.assertIsNone(positive_integer(value))


class PositiveIntegerArgumentTests(unittest.TestCase):
    def test_parses_integer_text_once(self):
        class CountingText(str):
            calls = 0

            def __int__(self):
                self.calls += 1
                return int(str(self))

        value = CountingText(" +3 ")
        self.assertIsNone(positive_integer(value))
        self.assertEqual(value.calls, 0)
        self.assertEqual(positive_integer_argument(value), 3)
        self.assertEqual(value.calls, 1)

    def test_converts_numeric_arguments_once_without_truncation(self):
        whole = CountingFloat(3.0)
        self.assertEqual(positive_integer_argument(whole), 3)
        self.assertEqual(whole.calls, 1)

        fractional = CountingFloat(1.5)
        with self.assertRaises(argparse.ArgumentTypeError):
            positive_integer_argument(fractional)
        self.assertEqual(fractional.calls, 1)

    def test_returns_integers_for_text_and_whole_numbers(self):
        valid = (" +3 ", b"3", bytearray(b"3"), 3, 3.0, Decimal(3), Fraction(6, 2))
        for value in valid:
            with self.subTest(value=value):
                result = positive_integer_argument(value)
                self.assertIs(type(result), int)
                self.assertEqual(result, 3)

    def test_rejects_invalid_text_booleans_and_fractions(self):
        for value in ("3.0", "0", "-1", b"bad", bytearray(), True, False, 1.5):
            with (
                self.subTest(value=value),
                self.assertRaises(argparse.ArgumentTypeError),
            ):
                positive_integer_argument(value)


class WorldDimensionTests(unittest.TestCase):
    def test_cli_defaults_to_ten_by_ten(self):
        args = parse_args([])

        self.assertEqual((args.width, args.height), (10, 10))
        self.assertEqual(args.cell_side, 32)

    def test_cli_accepts_independent_dimensions(self):
        args = parse_args(
            ["--width", "13", "--height", "7", "--cell-side", "24"]
        )

        self.assertEqual((args.width, args.height), (13, 7))
        self.assertEqual(args.cell_side, 24)

    def test_cli_defaults_unspecified_dimension_independently(self):
        args = parse_args(["--width", "13"])

        self.assertEqual((args.width, args.height), (13, 10))

    def test_cli_supplies_integer_dimensions_to_world_and_view(self):
        args = parse_args(
            [
                "--width= +13 ",
                "--height=7",
                "--cell-side=24",
                "--viewport-width=800",
                "--viewport-height=120",
            ]
        )
        for value in vars(args).values():
            self.assertIs(type(value), int)

        world = World(height=args.height, width=args.width)
        view = ViewTransform(
            world.width,
            world.height,
            args.viewport_width,
            args.viewport_height,
            scale=args.cell_side,
        )
        self.assertEqual(view.world_size, (13, 7))
        self.assertEqual(view.viewport_size, (800, 120))
        self.assertEqual(view.scale, 24)

    def test_viewport_options_do_not_change_world_dimensions_or_scale(self):
        args = parse_args(["--viewport-width", "800", "--viewport-height", "120"])

        self.assertEqual((args.viewport_width, args.viewport_height), (800, 120))
        self.assertEqual((args.width, args.height, args.cell_side), (10, 10, 32))

    def test_cli_rejects_non_positive_or_non_integer_dimensions(self):
        for option in (
            "--width",
            "--height",
            "--cell-side",
            "--viewport-width",
            "--viewport-height",
        ):
            for value in ("0", "-1", "1.5", "3.0", "bad", "nan", "inf", ""):
                with (
                    self.subTest(option=option, value=value),
                    contextlib.redirect_stderr(io.StringIO()),
                    self.assertRaises(SystemExit) as error,
                ):
                    parse_args([option, value])

                self.assertEqual(error.exception.code, 2)

    def test_world_converts_each_positional_dimension_once_height_first(self):
        height, width = CountingFloat(7), CountingFloat(13)
        world = World(height, width)
        self.assertEqual((world.width, world.height), (13, 7))
        self.assertEqual((height.calls, width.calls), (1, 1))

    def test_view_converts_each_dimension_once_on_construction_and_resize(self):
        dimensions = [CountingFloat(n) for n in (13, 7, 80, 40)]
        view = ViewTransform(*dimensions, scale=10)
        self.assertEqual(view.world_size, (13, 7))
        self.assertEqual(view.viewport_size, (80, 40))
        self.assertEqual([n.calls for n in dimensions], [1, 1, 1, 1])

        width, height = CountingFloat(90), CountingFloat(50)
        view.resize(width, height)
        self.assertEqual(view.viewport_size, (90, 50))
        self.assertEqual((width.calls, height.calls), (1, 1))

    def test_world_normalizes_valid_dimensions_to_integers(self):
        for height, width in ((7, 13), (7.0, 13.0), (Decimal(7), Fraction(26, 2))):
            with self.subTest(height=height, width=width):
                world = World(height=height, width=width)

                self.assertIs(type(world.height), int)
                self.assertIs(type(world.width), int)
                self.assertEqual((world.height, world.width), (7, 13))
                self.assertTrue(world.contains((12, 6)))
                self.assertFalse(world.contains((13, 6)))

    def test_world_rejects_invalid_dimensions_in_either_axis(self):
        text = ("7", b"7", bytearray(b"7"), "0", "1.5", "bad")
        invalid_values = (0, -1, 1.5, True, None, float("inf"), *text)

        for value in invalid_values:
            for height, width in ((value, 1), (1, value)):
                with (
                    self.subTest(height=height, width=width),
                    self.assertRaises(ValueError),
                ):
                    World(height=height, width=width)


class GridRenderingTests(unittest.TestCase):
    def test_horizontal_grid_lines_span_rectangular_world_width(self):
        cell_side = 32
        world = World(height=7, width=13)
        surface = pygame.Surface((world.width * cell_side, world.height * cell_side))

        view = ViewTransform(world.width, world.height, *surface.get_size(), cell_side)
        draw_grid(surface, view)

        pixel_x = world.height * cell_side + 10
        self.assertEqual(surface.get_at((pixel_x, cell_side)), GRID_COLOR)

    def test_grid_and_cursor_share_centered_boundaries_after_resize(self):
        view = ViewTransform(4, 2, 20, 10, scale=5)
        cursor = (1, 1)
        self.assertEqual(cell_rect(*cursor, view), pygame.Rect(5, 5, 5, 5))

        surface = pygame.Surface((31, 19))
        surface.fill(BACKGROUND_COLOR)
        view.resize(*surface.get_size())
        draw_grid(surface, view)
        rect = cell_rect(*cursor, view)

        self.assertEqual(rect, pygame.Rect(11, 10, 5, 5))
        self.assertEqual(surface.get_at(rect.midleft), GRID_COLOR)
        self.assertEqual(surface.get_at(rect.midtop), GRID_COLOR)
        for point in ((5, 10), (26, 10), (11, 4), (11, 15)):
            with self.subTest(point=point):
                self.assertEqual(surface.get_at(point), BACKGROUND_COLOR)

    def test_overflow_is_clipped_without_rescaling_the_grid_or_cursor(self):
        surface = pygame.Surface((24, 40))
        surface.fill(BACKGROUND_COLOR)
        view = ViewTransform(5, 2, *surface.get_size(), scale=10)
        view.scroll_to(1.5, 0)
        draw_grid(surface, view)

        self.assertEqual(cell_rect(2, 1, view), pygame.Rect(5, 20, 10, 10))
        self.assertEqual(surface.get_at((5, 25)), GRID_COLOR)
        self.assertEqual(surface.get_at((23, 20)), GRID_COLOR)
        self.assertEqual(surface.get_at((5, 5)), BACKGROUND_COLOR)
