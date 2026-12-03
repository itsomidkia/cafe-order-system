"""Busy-hours simulation and queue-length plotting (Sprint 4).

The simulation uses a virtual clock instead of sleeping, so a whole cafe day can
be simulated in a fraction of a second. Orders are created with a rate that
depends on the simulated hour and are inserted into the existing
``PreparationQueue``; urgent orders therefore keep their priority over normal
orders. The length of the waiting queue is sampled once per simulated minute.

Matplotlib is imported lazily inside :func:`plot_queue_length`, so the rest of
the application keeps working when the optional plotting dependency is missing.
"""

from __future__ import annotations

import math
import os
import random
from dataclasses import dataclass

from .order import Order
from .queue import PreparationQueue


DEFAULT_OPEN_HOUR = 8
DEFAULT_CLOSE_HOUR = 22

# Orders per hour for the default cafe day. Lunch (12-14) and the evening
# coffee break (17-20) are intentionally busier, which creates visible peaks.
DEFAULT_ARRIVAL_RATES = {
    8: 6,
    9: 9,
    10: 8,
    11: 12,
    12: 20,
    13: 18,
    14: 13,
    15: 8,
    16: 10,
    17: 16,
    18: 19,
    19: 17,
    20: 12,
    21: 6,
}

DEFAULT_URGENT_PROBABILITY = 0.2
DEFAULT_SAMPLE_SECONDS = 60
DEFAULT_SEED = 4
PEAK_RATIO = 0.7
PEAK_MERGE_GAP_SECONDS = 900
MIN_PREP_SECONDS = 60.0
EPSILON = 1e-9


@dataclass
class QueueSample:
    """Queue length at one point of the simulated clock."""

    time_seconds: float
    waiting: int
    urgent_waiting: int
    normal_waiting: int
    in_service: bool

    @property
    def total_in_system(self):
        return self.waiting + (1 if self.in_service else 0)


@dataclass
class PeakPeriod:
    """A contiguous window in which the queue stayed near its maximum."""

    start_seconds: float
    end_seconds: float
    peak_time_seconds: float
    peak_queue_length: int


@dataclass
class SimulationResult:
    """Everything produced by one busy-hours simulation run."""

    samples: list[QueueSample]
    queue: PreparationQueue
    hourly_arrivals: dict[int, int]
    initial_orders: list[Order]
    total_arrivals: int
    total_completed: int
    peak_queue_length: int
    peak_periods: list[PeakPeriod]
    open_hour: int
    close_hour: int
    sample_seconds: int

    @property
    def total_orders(self):
        return len(self.initial_orders) + self.total_arrivals

    @property
    def remaining_pending(self):
        return len(self.queue.pending())

    @property
    def peak_times_seconds(self):
        return [period.peak_time_seconds for period in self.peak_periods]

    @property
    def total_seconds(self):
        return (self.close_hour - self.open_hour) * 3600


def format_clock(time_seconds, open_hour=DEFAULT_OPEN_HOUR):
    """Convert seconds from the simulation start to a ``HH:MM`` clock label."""

    absolute = open_hour * 3600 + float(time_seconds)
    hour = int(absolute // 3600) % 24
    minute = int((absolute % 3600) // 60)
    return f"{hour:02d}:{minute:02d}"


def default_prep_seconds(order):
    """Simple single-barista service model: more units take more time."""

    return MIN_PREP_SECONDS + 30.0 * max(1, order.total_quantity())


def _make_order(menu, is_urgent, arrival_time, rng):
    order = Order(is_urgent=is_urgent, arrival_time=arrival_time)
    menu_items = list(menu)
    line_count = rng.randint(1, min(3, len(menu_items)))
    for menu_item in rng.sample(menu_items, line_count):
        order.add_item(menu_item, rng.randint(1, 2))
    return order


def _build_arrivals(menu, open_hour, close_hour, arrival_rates,
                    urgent_probability, rng):
    arrivals = []
    hourly_arrivals = {}

    for hour in range(open_hour, close_hour):
        raw_rate = arrival_rates.get(hour, 0)
        try:
            count = int(round(float(raw_rate)))
        except (TypeError, ValueError) as error:
            raise ValueError(
                f"arrival rate for hour {hour} must be a number"
            ) from error
        if count < 0:
            raise ValueError(f"arrival rate for hour {hour} can not be negative")

        hourly_arrivals[hour] = count
        hour_start = (hour - open_hour) * 3600
        for _ in range(count):
            arrival_time = hour_start + rng.random() * 3600.0
            order = _make_order(
                menu,
                is_urgent=rng.random() < urgent_probability,
                arrival_time=arrival_time,
                rng=rng,
            )
            arrivals.append((arrival_time, order))

    arrivals.sort(key=lambda entry: entry[0])
    return arrivals, hourly_arrivals


def _build_peak_period(samples, start_index, end_index, sample_seconds):
    peak_sample = samples[start_index]
    for sample in samples[start_index:end_index + 1]:
        if sample.waiting > peak_sample.waiting:
            peak_sample = sample

    return PeakPeriod(
        start_seconds=samples[start_index].time_seconds,
        end_seconds=samples[end_index].time_seconds + sample_seconds,
        peak_time_seconds=peak_sample.time_seconds,
        peak_queue_length=peak_sample.waiting,
    )


def find_peak_periods(samples, sample_seconds, ratio=PEAK_RATIO,
                      merge_gap_seconds=PEAK_MERGE_GAP_SECONDS):
    """Return the maximum queue length and the windows close to that maximum.

    A window is marked as busy when its queue length is at least ``ratio`` of
    the highest queue length seen during the simulation. Neighbouring busy
    windows separated by a short dip (at most ``merge_gap_seconds``) are merged
    so the chart shows one readable peak instead of many small fragments.
    """

    if not samples:
        return 0, []

    peak_length = max(sample.waiting for sample in samples)
    if peak_length <= 0:
        return 0, []

    threshold = max(1, math.ceil(peak_length * ratio))
    raw_windows = []
    start_index = None

    for index, sample in enumerate(samples):
        if sample.waiting >= threshold:
            if start_index is None:
                start_index = index
        elif start_index is not None:
            raw_windows.append((start_index, index - 1))
            start_index = None

    if start_index is not None:
        raw_windows.append((start_index, len(samples) - 1))

    merged_windows = []
    for start, end in raw_windows:
        if (merged_windows and
                (start - merged_windows[-1][1]) * sample_seconds
                <= merge_gap_seconds + EPSILON):
            merged_windows[-1] = (merged_windows[-1][0], end)
        else:
            merged_windows.append((start, end))

    periods = [
        _build_peak_period(samples, start, end, sample_seconds)
        for start, end in merged_windows
    ]
    return peak_length, periods


def simulate_busy_hours(menu, *, open_hour=DEFAULT_OPEN_HOUR,
                        close_hour=DEFAULT_CLOSE_HOUR, arrival_rates=None,
                        seed=DEFAULT_SEED, sample_seconds=DEFAULT_SAMPLE_SECONDS,
                        urgent_probability=DEFAULT_URGENT_PROBABILITY,
                        initial_order_count=0, prep_seconds=None, queue=None):
    """Simulate one cafe day and return the sampled queue lengths.

    ``arrival_rates`` maps an hour (for example ``12``) to the number of orders
    that arrive during that hour. Missing hours have no arrivals. The default
    table is :data:`DEFAULT_ARRIVAL_RATES`.

    ``initial_order_count`` places that many orders in the queue at opening
    time, before any hourly arrivals. This makes the starting queue visible and
    simulates orders that were already waiting when the day began.

    A single barista serves one order at a time. ``prep_seconds`` may be a
    function that receives an order and returns its preparation time; by default
    :func:`default_prep_seconds` is used. ``queue`` can be an existing
    :class:`PreparationQueue` (usually a fresh one) so the simulation always
    goes through the real queue and priority rules.
    """

    if len(menu) == 0:
        raise ValueError("the menu must contain at least one item")
    if not isinstance(open_hour, int) or not isinstance(close_hour, int):
        raise ValueError("open_hour and close_hour must be whole hours")
    if not 0 <= open_hour < 24 or not 0 < close_hour <= 24:
        raise ValueError("hours must be inside one day")
    if close_hour <= open_hour:
        raise ValueError("close_hour must be greater than open_hour")
    if sample_seconds <= 0:
        raise ValueError("sample_seconds must be positive")
    if not 0.0 <= urgent_probability <= 1.0:
        raise ValueError("urgent_probability must be between 0 and 1")
    if (isinstance(initial_order_count, bool)
            or not isinstance(initial_order_count, int)
            or initial_order_count < 0):
        raise ValueError("initial_order_count must be a non-negative integer")

    rates = DEFAULT_ARRIVAL_RATES if arrival_rates is None else arrival_rates
    rng = random.Random(seed)

    # Orders that were already waiting when the cafe opened. They are created
    # before the hourly arrivals so their order numbers are lower.
    initial_orders = [
        _make_order(
            menu,
            is_urgent=rng.random() < urgent_probability,
            arrival_time=0.0,
            rng=rng,
        )
        for _ in range(initial_order_count)
    ]

    arrivals, hourly_arrivals = _build_arrivals(
        menu, open_hour, close_hour, rates, urgent_probability, rng
    )

    queue = PreparationQueue() if queue is None else queue
    for order in initial_orders:
        queue.add(order)
    prep_function = default_prep_seconds if prep_seconds is None else prep_seconds

    def preparation_time(order):
        seconds = float(prep_function(order))
        if seconds <= 0:
            raise ValueError("prep_seconds must return a positive number")
        return seconds

    def start_next(at_seconds):
        order = queue.start_next(when=at_seconds)
        if order is None:
            return None
        return at_seconds + preparation_time(order)

    samples = []
    completed = 0
    next_sample = 0.0
    arrival_index = 0
    end_seconds = float((close_hour - open_hour) * 3600)
    infinity = float("inf")

    busy_until = None
    if queue.current is not None:
        started_at = queue.current.start_time
        busy_until = (
            (0.0 if started_at is None else float(started_at))
            + preparation_time(queue.current)
        )
    elif queue.orders:
        busy_until = start_next(0.0)

    def record_sample(at_seconds):
        pending = queue.pending()
        urgent = 0
        for order in pending:
            if order.is_urgent:
                urgent += 1
        samples.append(
            QueueSample(
                time_seconds=at_seconds,
                waiting=len(pending),
                urgent_waiting=urgent,
                normal_waiting=len(pending) - urgent,
                in_service=queue.current is not None,
            )
        )

    while next_sample <= end_seconds + EPSILON:
        next_arrival = (
            arrivals[arrival_index][0]
            if arrival_index < len(arrivals)
            else infinity
        )
        next_completion = (
            busy_until
            if queue.current is not None and busy_until is not None
            else infinity
        )
        event_time = min(next_arrival, next_completion, next_sample, end_seconds)

        # Add every order that has arrived by this event time.
        while (arrival_index < len(arrivals)
               and arrivals[arrival_index][0] <= event_time + EPSILON):
            queue.add(arrivals[arrival_index][1])
            arrival_index += 1

        # Finish any service that is complete at this event time. Starting the
        # next order at the exact finish time keeps the virtual clock accurate.
        while (queue.current is not None and busy_until is not None
               and busy_until <= event_time + EPSILON):
            finished_at = busy_until
            if queue.complete_current(when=finished_at) is not None:
                completed += 1
            busy_until = None
            if queue.current is None and queue.orders:
                busy_until = start_next(finished_at)

        # If the barista is free, begin the highest-priority waiting order.
        if queue.current is None and queue.orders:
            busy_until = start_next(event_time)

        if abs(event_time - next_sample) <= EPSILON:
            record_sample(next_sample)
            next_sample += sample_seconds

    peak_length, peak_periods = find_peak_periods(samples, sample_seconds)

    return SimulationResult(
        samples=samples,
        queue=queue,
        hourly_arrivals=hourly_arrivals,
        initial_orders=initial_orders,
        total_arrivals=len(arrivals),
        total_completed=completed,
        peak_queue_length=peak_length,
        peak_periods=peak_periods,
        open_hour=open_hour,
        close_hour=close_hour,
        sample_seconds=sample_seconds,
    )


def plot_queue_length(result, output_path=None, show=False):
    """Draw the queue-length chart, mark peak windows and save it as an image.

    Returns ``output_path``. Raises ``RuntimeError`` with installation advice
    when matplotlib is not available.
    """

    if output_path is None and not show:
        raise ValueError("provide output_path or set show=True")

    try:
        import matplotlib
    except ImportError as error:
        raise RuntimeError(
            "matplotlib is required for the chart. "
            "Install it with: python -m pip install -r requirements.txt"
        ) from error

    if output_path is not None and not show:
        matplotlib.use("Agg")

    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    from matplotlib.ticker import MaxNLocator

    elapsed_hours = [sample.time_seconds / 3600 for sample in result.samples]
    waiting = [sample.waiting for sample in result.samples]
    urgent_waiting = [sample.urgent_waiting for sample in result.samples]

    figure, axes = plt.subplots(figsize=(12, 6.5))
    figure.patch.set_facecolor("#f7f9fc")
    axes.set_facecolor("#ffffff")
    axes.step(
        elapsed_hours,
        waiting,
        where="post",
        color="#2563eb",
        linewidth=2.2,
        label="All waiting orders",
    )
    axes.step(
        elapsed_hours,
        urgent_waiting,
        where="post",
        color="#f59e0b",
        linewidth=1.7,
        linestyle="--",
        label="Urgent waiting orders",
    )
    axes.fill_between(
        elapsed_hours,
        waiting,
        step="post",
        color="#2563eb",
        alpha=0.12,
    )
    if result.peak_queue_length:
        axes.axhline(
            result.peak_queue_length,
            color="#dc2626",
            linewidth=1.2,
            linestyle=":",
            alpha=0.55,
            label="Peak queue length",
        )

    for index, period in enumerate(result.peak_periods):
        start_hour = max(0.0, period.start_seconds / 3600)
        end_hour = min(
            result.total_seconds / 3600,
            period.end_seconds / 3600,
        )
        if end_hour <= start_hour:
            end_hour = start_hour + result.sample_seconds / 3600
        axes.axvspan(
            start_hour,
            end_hour,
            color="#dc2626",
            alpha=0.10,
            label="Peak busy window" if index == 0 else None,
        )
        axes.annotate(
            f"Peak {format_clock(period.peak_time_seconds, result.open_hour)}\n"
            f"{period.peak_queue_length} orders",
            xy=(period.peak_time_seconds / 3600, period.peak_queue_length),
            xytext=(10, 20),
            textcoords="offset points",
            fontsize=9,
            color="#991b1b",
            bbox={
                "boxstyle": "round,pad=0.3",
                "facecolor": "#fff5f5",
                "edgecolor": "#dc2626",
                "alpha": 0.95,
            },
            arrowprops={"arrowstyle": "->", "color": "#dc2626", "lw": 1.1},
        )

    total_hours = int(round(result.total_seconds / 3600))
    tick_step = 2 if total_hours > 8 else 1
    tick_positions = list(range(0, total_hours + 1, tick_step))
    if tick_positions[-1] != total_hours:
        tick_positions.append(total_hours)
    axes.set_xticks(tick_positions)
    axes.set_xticklabels(
        [format_clock(position * 3600, result.open_hour)
         for position in tick_positions]
    )

    title = "Cafe queue length during simulated busy hours"
    if result.initial_orders:
        title += f"\n{len(result.initial_orders)} order(s) already waiting at opening"
    axes.set_title(
        title,
        fontsize=14,
        fontweight="bold",
        color="#1e293b",
        pad=14,
    )
    axes.set_xlabel("Simulated clock time", color="#334155")
    axes.set_ylabel("Queue length (waiting orders)", color="#334155")
    axes.set_xlim(0, result.total_seconds / 3600)
    axes.set_ylim(bottom=0)
    axes.yaxis.set_major_locator(MaxNLocator(integer=True))
    axes.grid(
        True,
        axis="y",
        color="#cbd5e1",
        linewidth=0.8,
        linestyle="--",
        alpha=0.7,
    )
    axes.set_axisbelow(True)
    axes.tick_params(colors="#334155")
    for side in ("top", "right"):
        axes.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        axes.spines[side].set_color("#94a3b8")

    handles, labels = axes.get_legend_handles_labels()
    unique_handles = {}
    for handle, label in zip(handles, labels):
        unique_handles.setdefault(label, handle)
    if "Peak busy window" in unique_handles:
        unique_handles["Peak busy window"] = Patch(
            color="#dc2626", alpha=0.2, label="Peak busy window"
        )
    axes.legend(
        unique_handles.values(),
        unique_handles.keys(),
        loc="upper left",
        frameon=True,
        facecolor="white",
        framealpha=0.95,
        edgecolor="#cbd5e1",
    )

    figure.tight_layout()

    if output_path is not None:
        directory = os.path.dirname(os.path.abspath(output_path))
        os.makedirs(directory, exist_ok=True)
        figure.savefig(output_path, dpi=150, bbox_inches="tight")
    if show:
        plt.show()
    plt.close(figure)

    return output_path
