import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import main
from cafe import Menu, Order, PreparationQueue


def run_place_order(answers):
    # Feeds `answers` to input(); fails (instead of hanging) if the function
    # asks for more answers than we prepared.
    menu = main.build_menu()
    queue = PreparationQueue()
    feed = iter(answers)

    def fake_input(prompt=""):
        try:
            return next(feed)
        except StopIteration:
            raise AssertionError("place_order asked for more input than expected")

    with patch("builtins.input", fake_input), redirect_stdout(io.StringIO()) as out:
        main.place_order(menu, queue)
    return queue, out.getvalue()


class PlaceOrderTests(unittest.TestCase):
    def setUp(self):
        Order.next_id = 1

    def test_finish_with_zero(self):
        queue, _ = run_place_order(["n", "1", "2", "0"])
        self.assertEqual(len(queue.pending()), 1)
        self.assertEqual(queue.pending()[0].total_quantity(), 2)

    def test_finish_with_empty_enter(self):
        queue, _ = run_place_order(["", "1", "", ""])
        self.assertEqual(len(queue.pending()), 1)

    def test_multiple_items(self):
        queue, _ = run_place_order(["y", "1", "1", "3", "2", "0"])
        order = queue.pending()[0]
        self.assertTrue(order.is_urgent)
        self.assertEqual(len(order.items), 2)
        self.assertEqual(order.total_quantity(), 3)

    def test_invalid_items_do_not_loop_forever(self):
        queue, out = run_place_order(["n", "abc", "99", "-4"])
        self.assertEqual(len(queue.pending()), 0)
        self.assertIn("Too many invalid entries", out)

    def test_invalid_counter_resets_after_valid_item(self):
        queue, _ = run_place_order(["n", "x", "x", "1", "1", "x", "x", "0"])
        self.assertEqual(len(queue.pending()), 1)

    def test_bad_quantity_falls_back_to_one(self):
        queue, _ = run_place_order(["n", "1", "zero", "0"])
        self.assertEqual(queue.pending()[0].total_quantity(), 1)

    def test_unclear_urgent_answer_stops_asking(self):
        queue, out = run_place_order(["maybe", "what", "huh", "1", "1", "0"])
        self.assertFalse(queue.pending()[0].is_urgent)
        self.assertIn("treating the order as normal", out)

    def test_empty_order_does_not_use_an_order_number(self):
        run_place_order(["n", "0"])
        self.assertEqual(Order.next_id, 1)


if __name__ == "__main__":
    unittest.main()


class ExtraInputTests(unittest.TestCase):
    def setUp(self):
        Order.next_id = 1

    def test_finish_words_and_persian_zero(self):
        for word in ("done", "q", "d", "۰"):
            Order.next_id = 1
            queue, _ = run_place_order(["n", "1", "1", word])
            self.assertEqual(len(queue.pending()), 1, word)

    def test_empty_menu_is_reported_without_asking_anything(self):
        menu = Menu()
        queue = PreparationQueue()
        with patch("builtins.input", side_effect=AssertionError("no input expected")), \
                redirect_stdout(io.StringIO()) as out:
            main.place_order(menu, queue)
        self.assertIn("menu is empty", out.getvalue())

    def test_menu_rejects_nan_inf_blank_and_non_numbers(self):
        menu = Menu()
        for bad_price in (float("nan"), float("inf"), -1, "3", True):
            with self.assertRaises(ValueError):
                menu.add_item("X", bad_price)
        with self.assertRaises(ValueError):
            menu.add_item("   ", 2)
        self.assertEqual(len(menu), 0)

    def test_add_menu_item_command_handles_nan(self):
        menu = Menu()
        with patch("builtins.input", side_effect=["Tea", "nan"]), \
                redirect_stdout(io.StringIO()):
            main.add_menu_item(menu)
        self.assertEqual(len(menu), 0)
