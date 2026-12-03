import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import main
from cafe import (
    Menu,
    Order,
    PreparationQueue,
    QueueSample,
    find_peak_periods,
    plot_queue_length,
    simulate_busy_hours,
)


def sample_menu():
    menu = Menu()
    tea = menu.add_item("Tea", 2)
    latte = menu.add_item("Latte", 4.5)
    cake = menu.add_item("Cheesecake", 5.5)
    return menu, tea, latte, cake


class SimulationTests(unittest.TestCase):
    def setUp(self):
        Order.next_id = 1

    def test_hourly_arrival_counts_follow_variable_rates(self):
        menu, _, _, _ = sample_menu()
        rates = {8: 2, 9: 5, 10: 1}

        result = simulate_busy_hours(
            menu,
            open_hour=8,
            close_hour=11,
            arrival_rates=rates,
            seed=2,
        )

        self.assertEqual(result.hourly_arrivals, rates)
        self.assertEqual(result.total_arrivals, 8)
        self.assertEqual(len(result.samples), 3 * 60 + 1)
        self.assertNotEqual(
            result.hourly_arrivals[8],
            result.hourly_arrivals[9],
        )

    def test_orders_use_the_real_queue_and_keep_priority_order(self):
        menu, _, _, _ = sample_menu()
        # A slow barista leaves many orders pending at closing time, so the
        # queue invariant can be checked after the simulation.
        result = simulate_busy_hours(
            menu,
            open_hour=8,
            close_hour=9,
            arrival_rates={8: 14},
            seed=0,
            urgent_probability=0.5,
            prep_seconds=lambda order: 1800,
        )

        pending = result.queue.pending()
        self.assertGreater(len(pending), 0)
        self.assertTrue(any(order.is_urgent for order in pending))
        self.assertTrue(any(not order.is_urgent for order in pending))

        # Urgent orders must all appear before normal orders.
        seen_normal = False
        for order in pending:
            if order.is_urgent:
                self.assertFalse(seen_normal)
            else:
                seen_normal = True

        # The result reflects the same queue used by the simulation.
        self.assertEqual(result.remaining_pending, len(pending))
        self.assertLessEqual(result.total_completed, result.total_arrivals)

    def test_queue_length_is_sampled_and_peaks_are_marked(self):
        menu, _, _, _ = sample_menu()
        result = simulate_busy_hours(
            menu,
            open_hour=8,
            close_hour=12,
            arrival_rates={8: 6, 9: 12, 10: 12, 11: 4},
            seed=5,
            prep_seconds=lambda order: 600,
        )

        times = [sample.time_seconds for sample in result.samples]
        self.assertEqual(times, sorted(times))
        self.assertEqual(times[0], 0)
        self.assertEqual(times[-1], 4 * 3600)

        highest = max(sample.waiting for sample in result.samples)
        self.assertEqual(result.peak_queue_length, highest)
        self.assertGreater(highest, 0)
        self.assertTrue(result.peak_periods)

        for period in result.peak_periods:
            self.assertGreaterEqual(period.peak_queue_length, 1)
            self.assertLessEqual(period.start_seconds, period.peak_time_seconds)
            self.assertLess(period.peak_time_seconds, period.end_seconds)
            self.assertLessEqual(
                period.end_seconds,
                result.total_seconds + result.sample_seconds,
            )
        self.assertEqual(
            result.peak_times_seconds,
            [period.peak_time_seconds for period in result.peak_periods],
        )

    def test_no_arrivals_means_no_peak(self):
        menu, _, _, _ = sample_menu()
        result = simulate_busy_hours(
            menu,
            open_hour=8,
            close_hour=9,
            arrival_rates={8: 0},
            seed=1,
        )

        self.assertEqual(result.total_arrivals, 0)
        self.assertEqual(result.total_completed, 0)
        self.assertEqual(result.peak_queue_length, 0)
        self.assertEqual(result.peak_periods, [])
        self.assertTrue(all(sample.waiting == 0 for sample in result.samples))

    def test_existing_orders_are_waiting_at_opening(self):
        menu, _, _, _ = sample_menu()
        result = simulate_busy_hours(
            menu,
            open_hour=8,
            close_hour=9,
            arrival_rates={8: 0},
            seed=1,
            initial_order_count=3,
            prep_seconds=lambda order: 3600,
        )

        self.assertEqual(len(result.initial_orders), 3)
        self.assertEqual(result.total_orders, 3)
        self.assertEqual(result.total_arrivals, 0)
        self.assertGreater(result.samples[0].waiting, 0)
        self.assertEqual(result.samples[0].total_in_system, 3)
        self.assertEqual(
            result.samples[0].waiting,
            result.samples[0].urgent_waiting
            + result.samples[0].normal_waiting,
        )

    def test_simulation_does_not_modify_live_queue_or_menu(self):
        menu, tea, _, _ = sample_menu()
        live_queue = PreparationQueue()
        existing = Order()
        existing.add_item(tea, 1)
        live_queue.add(existing)
        menu_snapshot = [
            (item.item_id, item.name, item.price) for item in menu
        ]

        simulate_busy_hours(
            menu,
            open_hour=8,
            close_hour=10,
            arrival_rates={8: 3, 9: 4},
            seed=3,
        )

        self.assertEqual(live_queue.pending(), [existing])
        self.assertEqual(
            [(item.item_id, item.name, item.price) for item in menu],
            menu_snapshot,
        )

    def test_invalid_simulation_parameters(self):
        menu, _, _, _ = sample_menu()

        with self.assertRaises(ValueError):
            simulate_busy_hours(Menu(), open_hour=8, close_hour=9)
        with self.assertRaises(ValueError):
            simulate_busy_hours(menu, open_hour=9, close_hour=9)
        with self.assertRaises(ValueError):
            simulate_busy_hours(menu, open_hour=8, close_hour=9,
                                sample_seconds=0)
        with self.assertRaises(ValueError):
            simulate_busy_hours(menu, open_hour=8, close_hour=9,
                                urgent_probability=1.5)
        with self.assertRaises(ValueError):
            simulate_busy_hours(menu, open_hour=8, close_hour=9,
                                arrival_rates={8: -1})
        with self.assertRaises(ValueError):
            simulate_busy_hours(menu, open_hour=8, close_hour=9,
                                initial_order_count=-1)
        with self.assertRaises(ValueError):
            simulate_busy_hours(menu, open_hour=8, close_hour=9,
                                initial_order_count=True)


class PeakPeriodTests(unittest.TestCase):
    def test_empty_samples_have_no_peak(self):
        self.assertEqual(find_peak_periods([], 60), (0, []))

    def test_only_zero_lengths_have_no_peak(self):
        samples = [
            QueueSample(0, 0, 0, 0, False),
            QueueSample(60, 0, 0, 0, False),
        ]
        self.assertEqual(find_peak_periods(samples, 60), (0, []))

    def test_busy_window_is_found(self):
        samples = [
            QueueSample(0, 1, 0, 1, False),
            QueueSample(60, 4, 1, 3, True),
            QueueSample(120, 4, 1, 3, True),
            QueueSample(180, 1, 0, 1, True),
        ]
        peak, periods = find_peak_periods(samples, 60, ratio=0.5)
        self.assertEqual(peak, 4)
        self.assertEqual(len(periods), 1)
        self.assertEqual(periods[0].peak_queue_length, 4)
        self.assertEqual(periods[0].start_seconds, 60)
        self.assertEqual(periods[0].end_seconds, 180)

    def test_short_dip_does_not_split_the_peak(self):
        samples = [
            QueueSample(0, 4, 1, 3, True),
            QueueSample(60, 2, 0, 2, True),
            QueueSample(120, 4, 1, 3, True),
            QueueSample(180, 0, 0, 0, False),
        ]
        peak, periods = find_peak_periods(
            samples, 60, ratio=0.5, merge_gap_seconds=60
        )
        self.assertEqual(peak, 4)
        self.assertEqual(len(periods), 1)
        self.assertEqual(periods[0].start_seconds, 0)
        self.assertEqual(periods[0].end_seconds, 180)


class PlotTests(unittest.TestCase):
    def setUp(self):
        Order.next_id = 1

    def test_chart_is_saved_as_an_image(self):
        menu, _, _, _ = sample_menu()
        result = simulate_busy_hours(
            menu,
            open_hour=8,
            close_hour=12,
            arrival_rates={8: 5, 9: 9, 10: 8, 11: 4},
            seed=7,
        )

        with tempfile.TemporaryDirectory() as temporary:
            path = os.path.join(temporary, "nested", "queue.png")
            returned = plot_queue_length(result, output_path=path)

            self.assertEqual(returned, path)
            self.assertTrue(os.path.exists(path))
            self.assertGreater(os.path.getsize(path), 0)

    def test_plot_requires_a_destination(self):
        menu, _, _, _ = sample_menu()
        result = simulate_busy_hours(menu, open_hour=8, close_hour=9,
                                     arrival_rates={8: 1}, seed=1)
        with self.assertRaises(ValueError):
            plot_queue_length(result)


class MainIntegrationTests(unittest.TestCase):
    def setUp(self):
        Order.next_id = 1

    def test_busy_hours_command_prints_summary_and_saves_chart(self):
        menu, _, _, _ = sample_menu()
        output = io.StringIO()

        with patch.object(main, "plot_queue_length",
                          return_value="chart.png") as plot, \
                redirect_stdout(output):
            main.run_busy_hours_simulation(menu)

        text = output.getvalue()
        self.assertIn("CAFE BUSY-HOURS SIMULATION", text)
        self.assertIn("Existing orders", text)
        self.assertIn("New arrivals", text)
        self.assertIn("Total orders", text)
        self.assertIn("Peak queue length", text)
        self.assertIn("Peak busy windows:", text)
        self.assertIn("Hourly arrivals:", text)
        self.assertIn("Chart saved to", text)
        plot.assert_called_once()

    def test_empty_menu_is_reported(self):
        output = io.StringIO()
        with patch.object(main, "plot_queue_length") as plot, \
                redirect_stdout(output):
            main.run_busy_hours_simulation(Menu())

        self.assertIn("menu is empty", output.getvalue())
        plot.assert_not_called()

    def test_main_menu_routes_option_11(self):
        with patch("builtins.input", side_effect=["11", "0"]), \
                patch.object(main, "run_busy_hours_simulation") as run, \
                redirect_stdout(io.StringIO()):
            main.main()

        run.assert_called_once()


if __name__ == "__main__":
    unittest.main()
