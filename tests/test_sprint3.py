import io
import unittest
from contextlib import redirect_stdout

from cafe import (
    CancelStack,
    Menu,
    Order,
    PreparationQueue,
    build_daily_report,
    print_daily_report,
)


def sample_menu():
    menu = Menu()
    tea = menu.add_item("Tea", 2)
    latte = menu.add_item("Latte", 4.5)
    cake = menu.add_item("Cheesecake", 5.5)
    return menu, tea, latte, cake


def order_with(*lines, is_urgent=False):
    order = Order(is_urgent=is_urgent)
    for menu_item, quantity in lines:
        order.add_item(menu_item, quantity)
    return order


def completed_with(*lines, start=0.0, finish=10.0):
    order = order_with(*lines)
    order.start_preparation(start)
    order.finish_preparation(finish)
    return order


class CancelStackTests(unittest.TestCase):
    def test_empty_stack(self):
        stack = CancelStack()
        self.assertTrue(stack.is_empty())
        self.assertEqual(stack.size(), 0)
        self.assertIsNone(stack.pop())
        self.assertIsNone(stack.peek())

    def test_push_pop_peek_is_lifo(self):
        stack = CancelStack()
        first = Order()
        second = Order()
        stack.push(first)
        stack.push(second)
        self.assertEqual(stack.size(), 2)
        self.assertIs(stack.peek(), second)
        self.assertIs(stack.pop(), second)
        self.assertIs(stack.peek(), first)
        self.assertIs(stack.pop(), first)
        self.assertTrue(stack.is_empty())

    def test_capacity_drops_oldest(self):
        stack = CancelStack(capacity=3)
        orders = [Order() for _ in range(4)]
        for order in orders:
            stack.push(order)
        self.assertEqual(stack.size(), 3)
        self.assertIs(stack.peek(), orders[3])
        self.assertIs(stack.pop(), orders[3])
        self.assertIs(stack.pop(), orders[2])
        self.assertIs(stack.pop(), orders[1])
        self.assertIsNone(stack.pop())

    def test_invalid_capacity(self):
        with self.assertRaises(ValueError):
            CancelStack(capacity=0)

    def test_wraps_after_popping(self):
        stack = CancelStack(capacity=2)
        first, second, third = Order(), Order(), Order()
        stack.push(first)
        stack.push(second)
        stack.pop()
        stack.push(third)
        self.assertEqual(stack.size(), 2)
        self.assertIs(stack.pop(), third)
        self.assertIs(stack.pop(), first)


class CancellationTests(unittest.TestCase):
    def test_cancel_removes_only_target_and_keeps_order(self):
        menu, tea, latte, cake = sample_menu()
        queue = PreparationQueue()
        urgent = order_with((latte, 1), is_urgent=True)
        first = order_with((tea, 1))
        middle = order_with((cake, 1))
        last = order_with((tea, 2))
        for order in (first, urgent, middle, last):
            queue.add(order)

        self.assertEqual(
            [o.order_id for o in queue.pending()],
            [urgent.order_id, first.order_id, middle.order_id, last.order_id],
        )

        cancelled = queue.cancel(first.order_id)
        self.assertIs(cancelled, first)
        self.assertEqual(
            [o.order_id for o in queue.pending()],
            [urgent.order_id, middle.order_id, last.order_id],
        )

    def test_cancel_unknown_order_changes_nothing(self):
        menu, tea, _, _ = sample_menu()
        queue = PreparationQueue()
        order = order_with((tea, 1))
        queue.add(order)
        before = [o.order_id for o in queue.pending()]

        self.assertIsNone(queue.cancel(999999))
        self.assertEqual([o.order_id for o in queue.pending()], before)

    def test_order_in_preparation_is_not_cancellable(self):
        menu, tea, _, _ = sample_menu()
        queue = PreparationQueue()
        order = order_with((tea, 1))
        queue.add(order)

        started = queue.start_next(when=100.0)
        self.assertIs(started, order)
        self.assertEqual(order.start_time, 100.0)
        self.assertIsNone(queue.cancel(order.order_id))
        self.assertIs(queue.current, order)

    def test_completed_order_is_not_cancellable(self):
        menu, tea, _, _ = sample_menu()
        queue = PreparationQueue()
        order = order_with((tea, 1))
        queue.add(order)
        queue.start_next(when=100.0)
        queue.complete_current(when=110.0)

        self.assertIsNone(queue.cancel(order.order_id))
        self.assertEqual(queue.completed_orders, [order])


class RestoreTests(unittest.TestCase):
    def test_restore_is_lifo(self):
        menu, tea, _, _ = sample_menu()
        queue = PreparationQueue()
        stack = CancelStack()
        first = order_with((tea, 1))
        second = order_with((tea, 2))
        queue.add(first)
        queue.add(second)

        stack.push(queue.cancel(first.order_id))
        stack.push(queue.cancel(second.order_id))
        self.assertIs(stack.peek(), second)

        restored = queue.restore(stack.peek())
        self.assertIs(restored, second)
        stack.pop()
        self.assertEqual([o.order_id for o in queue.pending()],
                         [second.order_id])

    def test_restored_urgent_goes_before_normals_after_other_urgents(self):
        menu, tea, latte, _ = sample_menu()
        queue = PreparationQueue()
        first_urgent = order_with((tea, 1), is_urgent=True)
        second_urgent = order_with((latte, 1), is_urgent=True)
        normal = order_with((tea, 1))
        queue.add(first_urgent)
        queue.add(second_urgent)
        queue.add(normal)

        cancelled = queue.cancel(second_urgent.order_id)
        self.assertIs(cancelled, second_urgent)
        self.assertEqual(
            [o.order_id for o in queue.pending()],
            [first_urgent.order_id, normal.order_id],
        )

        queue.restore(cancelled)
        self.assertEqual(
            [o.order_id for o in queue.pending()],
            [first_urgent.order_id, second_urgent.order_id, normal.order_id],
        )

    def test_restored_normal_goes_after_all_urgent_orders(self):
        menu, tea, latte, _ = sample_menu()
        queue = PreparationQueue()
        urgent = order_with((latte, 1), is_urgent=True)
        existing = order_with((tea, 1))
        restored = order_with((tea, 2))
        queue.add(urgent)
        queue.add(existing)
        queue.add(restored)

        queue.cancel(restored.order_id)
        queue.restore(restored)
        self.assertEqual(
            [o.order_id for o in queue.pending()],
            [urgent.order_id, existing.order_id, restored.order_id],
        )

    def test_failed_restore_does_not_affect_stack(self):
        menu, tea, _, _ = sample_menu()
        queue = PreparationQueue()
        stack = CancelStack()
        order = order_with((tea, 1))
        queue.add(order)
        stack.push(order)

        # The order is already pending, so reinsertion is rejected.
        self.assertIsNone(queue.restore(order))
        self.assertEqual(stack.size(), 1)
        self.assertIs(stack.peek(), order)

    def test_completed_order_cannot_be_restored(self):
        menu, tea, _, _ = sample_menu()
        queue = PreparationQueue()
        order = order_with((tea, 1))
        queue.add(order)
        queue.start_next(when=1.0)
        queue.complete_current(when=2.0)

        self.assertIsNone(queue.restore(order))
        self.assertEqual(len(queue.completed_orders), 1)


class CompletedOrderTests(unittest.TestCase):
    def test_timestamps_and_completed_list(self):
        menu, tea, _, _ = sample_menu()
        queue = PreparationQueue()
        order = order_with((tea, 1))
        queue.add(order)

        self.assertIsNone(queue.complete_current())
        self.assertIs(queue.start_next(when=100.0), order)
        self.assertEqual(order.start_time, 100.0)

        self.assertIs(queue.complete_current(when=160.0), order)
        self.assertEqual(order.finish_time, 160.0)
        self.assertEqual(order.order_time(), 60.0)
        self.assertEqual(queue.completed_orders, [order])
        self.assertEqual(queue.pending(), [])

        # Completing again does nothing and never duplicates the order.
        self.assertIsNone(queue.complete_current())
        self.assertEqual(len(queue.completed_orders), 1)

    def test_pending_and_cancelled_orders_are_not_completed(self):
        menu, tea, _, _ = sample_menu()
        queue = PreparationQueue()
        pending = order_with((tea, 1))
        cancelled = order_with((tea, 2))
        queue.add(pending)
        queue.add(cancelled)

        removed = queue.cancel(cancelled.order_id)
        self.assertIs(removed, cancelled)
        self.assertNotIn(cancelled, queue.completed_orders)
        self.assertNotIn(pending, queue.completed_orders)


class DailyReportTests(unittest.TestCase):
    def test_empty_report(self):
        menu, _, _, _ = sample_menu()
        report = build_daily_report(menu, [])
        self.assertEqual(report.best_sellers, [])
        self.assertEqual(report.total_revenue, 0)
        self.assertIsNone(report.average_prep_seconds)

        output = io.StringIO()
        with redirect_stdout(output):
            print_daily_report(report)
        text = output.getvalue()
        self.assertIn("No sales data", text)
        self.assertIn("No data", text)

    def test_best_seller_and_revenue(self):
        menu, tea, latte, cake = sample_menu()
        completed = [
            completed_with((tea, 2), (latte, 1), start=0, finish=30),
            completed_with((cake, 3), start=10, finish=70),
        ]
        report = build_daily_report(menu, completed)
        self.assertEqual(report.best_sellers, [("Cheesecake", 3)])
        self.assertAlmostEqual(report.total_revenue, 25.0)

    def test_tied_best_sellers_are_all_reported(self):
        menu, tea, latte, _ = sample_menu()
        completed = [
            completed_with((tea, 2), start=0, finish=1),
            completed_with((latte, 2), start=0, finish=1),
        ]
        report = build_daily_report(menu, completed)
        self.assertEqual(
            sorted(report.best_sellers),
            sorted([("Tea", 2), ("Latte", 2)]),
        )

    def test_removed_menu_item_stays_historical(self):
        menu = Menu()
        tea = menu.add_item("Tea", 2)
        old_order = order_with((tea, 2))
        menu.remove_item(tea.item_id)
        menu.add_item("Coffee", 3)

        report = build_daily_report(menu, [old_order])
        self.assertEqual(report.best_sellers, [("Tea", 2)])
        self.assertAlmostEqual(report.total_revenue, 4.0)

        output = io.StringIO()
        with redirect_stdout(output):
            print_daily_report(report)
        self.assertIn("Tea (2 sold)", output.getvalue())

    def test_historical_price_is_used(self):
        menu = Menu()
        tea = menu.add_item("Tea", 2)
        old_order = order_with((tea, 2))
        tea.price = 99.0  # change current menu price after the sale

        report = build_daily_report(menu, [old_order])
        self.assertAlmostEqual(report.total_revenue, 4.0)

    def test_average_uses_valid_durations_only(self):
        menu, tea, _, _ = sample_menu()
        completed = [
            completed_with((tea, 1), start=0, finish=30),
            completed_with((tea, 1), start=100, finish=160),
        ]
        missing = order_with((tea, 1))
        missing.start_time = 5.0
        completed.append(missing)

        report = build_daily_report(menu, completed)
        self.assertAlmostEqual(report.average_prep_seconds, 45.0)

    def test_report_is_read_only(self):
        menu, tea, latte, _ = sample_menu()
        first = completed_with((tea, 2), start=0, finish=30)
        second = completed_with((latte, 1), start=10, finish=40)
        completed = [first, second]

        menu_snapshot = [(item.item_id, item.name, item.price) for item in menu]
        completed_snapshot = list(completed)
        first_snapshot = (first.start_time, first.finish_time, list(first.items))
        second_snapshot = (second.start_time, second.finish_time, list(second.items))

        build_daily_report(menu, completed)
        build_daily_report(menu, completed)

        self.assertEqual(
            [(item.item_id, item.name, item.price) for item in menu],
            menu_snapshot,
        )
        self.assertEqual(completed, completed_snapshot)
        self.assertEqual(
            (first.start_time, first.finish_time, list(first.items)),
            first_snapshot,
        )
        self.assertEqual(
            (second.start_time, second.finish_time, list(second.items)),
            second_snapshot,
        )

    def test_print_report_shows_all_metrics(self):
        menu, tea, _, _ = sample_menu()
        report = build_daily_report(
            menu,
            [completed_with((tea, 2), start=0, finish=60)],
        )
        output = io.StringIO()
        with redirect_stdout(output):
            print_daily_report(report)
        text = output.getvalue()
        self.assertIn("Tea (2 sold)", text)
        self.assertIn("$4.00", text)
        self.assertIn("60.0 seconds", text)


class ManualScenarioTests(unittest.TestCase):
    def test_full_sprint_scenario(self):
        menu = Menu()
        tea = menu.add_item("Tea", 2)
        water = menu.add_item("Water", 0)
        latte = menu.add_item("Latte", 4.5)
        espresso = menu.add_item("Espresso", 3)
        cake = menu.add_item("Cheesecake", 5.5)

        queue = PreparationQueue()
        stack = CancelStack()

        n1 = order_with((tea, 2))
        u1 = order_with((latte, 1), is_urgent=True)
        n2 = order_with((cake, 3))
        u2 = order_with((espresso, 2), is_urgent=True)
        n3 = order_with((water, 1))
        for order in (n1, u1, n2, u2, n3):
            queue.add(order)

        # Urgent orders are first, in FIFO order, then normal orders.
        self.assertEqual(
            [o.order_id for o in queue.pending()],
            [u1.order_id, u2.order_id, n1.order_id, n2.order_id, n3.order_id],
        )

        # Cancel two pending orders in a known order.
        stack.push(queue.cancel(n1.order_id))
        stack.push(queue.cancel(n2.order_id))
        self.assertEqual(
            [o.order_id for o in queue.pending()],
            [u1.order_id, u2.order_id, n3.order_id],
        )
        self.assertEqual(stack.size(), 2)

        # Restore once: the second cancellation comes back, after normals.
        restored = queue.restore(stack.peek())
        self.assertIs(restored, n2)
        stack.pop()
        self.assertEqual(
            [o.order_id for o in queue.pending()],
            [u1.order_id, u2.order_id, n3.order_id, n2.order_id],
        )
        self.assertEqual(queue.position(n2.order_id), 4)

        # Prepare and complete three orders with known timestamps.
        for start, finish in ((0.0, 60.0), (100.0, 220.0), (300.0, 360.0)):
            started = queue.start_next(when=start)
            self.assertIsNotNone(started)
            self.assertEqual(started.start_time, start)
            finished = queue.complete_current(when=finish)
            self.assertIs(finished, started)
            self.assertEqual(finished.finish_time, finish)

        self.assertEqual(
            [o.order_id for o in queue.completed_orders],
            [u1.order_id, u2.order_id, n3.order_id],
        )
        for order in queue.completed_orders:
            self.assertIsNotNone(order.start_time)
            self.assertIsNotNone(order.finish_time)

        # Pending and cancelled orders never appear in completed_orders.
        self.assertNotIn(n2, queue.completed_orders)
        self.assertNotIn(n1, queue.completed_orders)
        self.assertEqual(stack.size(), 1)
        self.assertIs(stack.peek(), n1)

        # Hand-calculated report values.
        report = build_daily_report(menu, queue.completed_orders)
        self.assertEqual(report.best_sellers, [("Espresso", 2)])
        self.assertAlmostEqual(report.total_revenue, 10.5)
        self.assertAlmostEqual(report.average_prep_seconds, 80.0)

        # Printing twice changes nothing and gives the same values.
        first = io.StringIO()
        with redirect_stdout(first):
            print_daily_report(report)
        second = io.StringIO()
        with redirect_stdout(second):
            print_daily_report(report)
        self.assertEqual(first.getvalue(), second.getvalue())
        self.assertEqual(len(queue.completed_orders), 3)
        self.assertEqual(stack.size(), 1)
        self.assertEqual(len(queue.pending()), 1)


if __name__ == "__main__":
    unittest.main()
