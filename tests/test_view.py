import math
import unittest

from dronesim.view import ViewTransform


class ViewTransformTests(unittest.TestCase):
    def assert_point_close(self, actual, expected):
        for a, b in zip(actual, expected, strict=True):
            self.assertTrue(
                math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9),
                f"{actual} is not close to {expected}",
            )

    def test_centers_a_smaller_world_without_rounding_or_stretching(self):
        view = ViewTransform(4, 2, 51, 37, scale=10)
        view.scroll_to(1, 1)

        self.assertEqual(view.scroll_offset, (0, 0))
        self.assertEqual(view.world_to_screen((0, 0)), (5.5, 8.5))
        self.assertEqual(view.world_to_screen((4, 2)), (45.5, 28.5))
        self.assert_point_close(view.screen_to_world((0, 0)), (-0.55, -0.85))
        self.assert_point_close(view.screen_to_world((51, 37)), (4.55, 2.85))

    def test_exact_fit_has_no_margin_or_scroll_range(self):
        view = ViewTransform(13, 7, 416, 224, scale=32)
        self.assertEqual(view.max_scroll_offset, (0, 0))
        self.assertEqual(view.world_to_screen((0, 0)), (0, 0))
        self.assertEqual(view.world_to_screen((13, 7)), (416, 224))

    def test_one_pixel_viewport_can_scroll_to_the_far_corner(self):
        view = ViewTransform(13, 7, 1, 1, scale=0.25)
        view.scroll_to(13, 7)
        self.assertEqual(view.scroll_offset, (9, 3))
        self.assertEqual(view.world_to_screen((13, 7)), (1, 1))

    def test_horizontal_scroll_and_vertical_centering_are_independent(self):
        view = ViewTransform(13, 7, 320, 320, scale=32)
        self.assertEqual(view.max_scroll_offset, (3, 0))
        view.scroll_to(1.25, 5)
        self.assertEqual(view.scroll_offset, (1.25, 0))
        self.assertEqual(view.world_to_screen((2, 1)), (24, 80))

        view.scroll_to(100, 0)
        self.assertEqual(view.world_to_screen((13, 7)), (320, 272))

    def test_both_axes_reach_each_edge_with_partial_cells_visible(self):
        view = ViewTransform(20, 10, 85, 42, scale=10)
        self.assert_point_close(view.max_scroll_offset, (11.5, 5.8))
        view.scroll_to(-10, 20)
        self.assert_point_close(view.screen_to_world((0, 42)), (0, 10))
        view.scroll_to(20, -10)
        self.assert_point_close(view.screen_to_world((85, 0)), (20, 0))

    def test_resize_preserves_valid_offsets_and_clamps_each_axis(self):
        view = ViewTransform(20, 10, 80, 40, scale=10)
        view.scroll_to(8.5, 4.25)
        view.resize(150, 50)
        self.assertEqual(view.viewport_size, (150, 50))
        self.assertEqual(view.scroll_offset, (5, 4.25))
        view.resize(240, 50)
        self.assertEqual(view.scroll_offset, (0, 4.25))
        self.assertEqual(view.world_to_screen((0, 5)), (20, 7.5))
        view.resize(80, 120)
        self.assertEqual(view.scale, 10)
        self.assertEqual(view.max_scroll_offset, (12, 0))
        self.assertEqual(view.scroll_offset, (0, 0))
        self.assertEqual(view.world_to_screen((0, 0)), (0, 10))

    def test_fractional_scale_and_offsets_round_trip_in_both_directions(self):
        view = ViewTransform(120, 80, 200, 500, scale=3.7)
        view.scroll_to(17.3, 0)
        for point in ((0, 0), (18.2, 6.7), (120, 80), (200, 500)):
            with self.subTest(point=point):
                self.assert_point_close(
                    view.screen_to_world(view.world_to_screen(point)), point
                )
                self.assert_point_close(
                    view.world_to_screen(view.screen_to_world(point)), point
                )

    def test_views_share_no_mutable_state_and_leave_input_position_unchanged(self):
        size = (20, 10)
        cursor = [5, 3]
        first = ViewTransform(*size, 80, 40, scale=10)
        second = ViewTransform(*size, 80, 40, scale=10)
        first.scroll_to(1, 1)
        first.resize(90, 50)
        self.assertEqual(first.world_to_screen(cursor), (40, 20))
        self.assertEqual(second.world_to_screen(cursor), (50, 30))
        self.assertEqual(first.world_size, size)
        self.assertEqual(cursor, [5, 3])

    def test_view_properties_are_read_only(self):
        view = ViewTransform(10, 8, 50, 40, scale=10)
        for name in (
            "world_size",
            "viewport_size",
            "scale",
            "scroll_offset",
            "max_scroll_offset",
        ):
            with self.subTest(name=name), self.assertRaises(AttributeError):
                setattr(view, name, 0)

    def test_whole_numeric_dimensions_are_stored_as_integers(self):
        view = ViewTransform(20.0, 10.0, 80.0, 40.0, scale=2.5)
        self.assertEqual(view.world_size, (20, 10))
        self.assertEqual(view.viewport_size, (80, 40))
        for dimension in (*view.world_size, *view.viewport_size):
            self.assertIs(type(dimension), int)

    def test_converts_scale_and_scroll_offsets_once(self):
        class FloatInput:
            def __init__(self, value):
                self.value = value
                self.calls = 0

            def __float__(self):
                self.calls += 1
                return self.value

        scale = FloatInput(10.0)
        view = ViewTransform(20, 10, 80, 40, scale=scale)
        x, y = FloatInput(0.0), FloatInput(4.25)
        view.scroll_to(x, y)
        self.assertEqual(view.scale, 10.0)
        self.assertEqual(view.scroll_offset, (0.0, 4.25))
        self.assertEqual((scale.calls, x.calls, y.calls), (1, 1, 1))

    def test_invalid_dimensions_and_scale_raise_value_error(self):
        text = ("3", b"3", bytearray(b"3"))
        for bad in (0, -1, True, None, math.inf, math.nan, 10**400, *text):
            for index in range(5):
                args: list[object] = [20, 10, 80, 40, 10]
                args[index] = bad
                with self.subTest(args=args), self.assertRaises(ValueError):
                    ViewTransform(*args)
        with self.assertRaises(ValueError):
            ViewTransform(20, 10, 80, 40, scale=1e308)
        with self.assertRaises(ValueError):
            ViewTransform(20, 10, 80, 40, scale=1e-320)

    def test_failed_updates_leave_the_previous_view_intact(self):
        view = ViewTransform(20, 10, 80, 40, scale=10)
        view.scroll_to(3, 4)
        for bad in (True, None, math.inf, -math.inf, math.nan, 10**400, "3"):
            for offsets in ((1, bad), (bad, 1)):
                with self.subTest(offsets=offsets), self.assertRaises(ValueError):
                    view.scroll_to(*offsets)
                self.assertEqual(view.scroll_offset, (3, 4))
        for bad in (0, -1, 1.5, math.nan, 10**400, "3", b"3", bytearray(b"3")):
            for size in ((400, bad), (bad, 200)):
                with self.subTest(size=size), self.assertRaises(ValueError):
                    view.resize(*size)
        self.assertEqual(view.viewport_size, (80, 40))
        self.assertEqual(view.scroll_offset, (3, 4))
        self.assertEqual(view.max_scroll_offset, (12, 6))
        self.assertEqual(view.world_to_screen((3, 4)), (0, 0))
