# Sprint 4 - Busy-Hours Simulation and Final Presentation

## 1. Goal

Sprint 4 adds a repeatable simulation of the cafe's busiest hours and a
Matplotlib chart that shows how the waiting queue changes over time. The
simulation reuses the existing order, menu and queue classes; it does not
replace or duplicate the Sprint 1-3 business logic.

## 2. What was added

| File | Purpose |
|---|---|
| `cafe/simulation.py` | Virtual-clock simulation, queue sampling, peak detection, chart plotting |
| `main.py` | New menu option `[11] Simulate busy hours` and a printed summary |
| `tests/test_sprint4.py` | Tests for arrival rates, priority handling, sampling, peaks, plotting and menu integration |
| `requirements.txt` | Matplotlib dependency for the chart |
| `docs/complexity.md` | New Sprint 4 time and space analysis |
| `docs/queue_simulation.png` | Example chart produced by the default simulation |

The existing files `menu.py`, `order.py`, `queue.py`, `report.py` and
`stack.py` keep their Sprint 1-3 behavior unchanged.

## 3. How the simulation works

### 3.1 Virtual clock

The simulation does not sleep in real time. It keeps a virtual clock in seconds
and jumps directly from one event to the next:

1. the next order arrival,
2. the next preparation completion,
3. the next queue-length sample.

A full 14-hour cafe day therefore runs in a fraction of a second and is fully
repeatable when the same random seed is used.

### 3.2 Orders already waiting at opening

The menu command starts the simulation with three existing orders in the queue.
They are created with `initial_order_count=3` and arrival time `0`, before any
hourly arrivals. This shows a realistic starting load and demonstrates that the
simulation can continue from an existing queue state.

The summary separates them from new traffic:

- **Existing orders**: orders waiting when the day begins;
- **New arrivals**: orders generated from the hourly rate table;
- **Total orders**: existing orders plus new arrivals.

`initial_order_count` may be changed or set to `0` when calling
`simulate_busy_hours` directly.

### 3.3 Variable arrival rate

`DEFAULT_ARRIVAL_RATES` maps each hour of the day to the number of orders that
arrive in that hour:

| Hour | Orders | Hour | Orders |
|---:|---:|---:|---:|
| 08:00 | 6 | 15:00 | 8 |
| 09:00 | 9 | 16:00 | 10 |
| 10:00 | 8 | 17:00 | 16 |
| 11:00 | 12 | 18:00 | 19 |
| 12:00 | 20 | 19:00 | 17 |
| 13:00 | 18 | 20:00 | 12 |
| 14:00 | 13 | 21:00 | 6 |

Arrival times inside each hour are spread randomly. This makes lunch
(12:00-14:00) and the evening coffee break (17:00-20:00) busier than the rest
of the day, producing visible peaks in the queue chart.

### 3.4 Real queue and priority rules

Every simulated order is an `Order` and is inserted with
`PreparationQueue.add`. The existing queue behavior is therefore preserved:

- urgent orders are placed after earlier urgent orders but before every normal
  order;
- normal orders keep FIFO order;
- one barista prepares one order at a time, using `start_next` and
  `complete_current`.

Preparation time uses the order size:
`60 seconds + 30 seconds per ordered unit`, so larger orders take longer.

### 3.5 Queue-length sampling

The queue length is sampled once per simulated minute (configurable with
`sample_seconds`). Each sample records:

- total waiting orders,
- urgent waiting orders,
- normal waiting orders,
- whether an order is currently in preparation.

Only waiting orders count as queue length; the order being prepared is the
current order, not part of the waiting queue.

### 3.6 Peak detection

The highest queue length in the run is the peak. Any sample with at least 70% of
that peak is part of a busy window. Windows separated by a short dip (fifteen
minutes or less) are merged so the chart shows one readable peak rather than
many small fragments. Each peak window stores its start, end, highest point and
maximum queue length.

### 3.7 Chart

`plot_queue_length` draws:

- a blue step line for all waiting orders,
- a dashed orange line for urgent waiting orders,
- light-blue shading below the queue length,
- red shaded peak windows,
- an annotation with the peak clock time and queue length,
- clock labels such as `08:00`, `10:00`, ..., `22:00`.

The application saves the chart to `docs/queue_simulation.png`.

## 4. Install and run

### 4.1 Install

From the repository root:

```text
python -m pip install -r requirements.txt
```

Only Matplotlib is external. Python 3.10 or newer is recommended because the
project uses modern type hints in the new simulation module.

### 4.2 Run the application

```text
python main.py
```

Choose:

```text
[11] Simulate busy hours
```

The program prints the total arrivals, completed orders, remaining waiting
orders, peak queue length, peak windows and hourly arrival counts, then saves
the chart.

### 4.3 Run the tests

```text
python -m unittest discover -v
```

The same command runs the Sprint 1-3 tests and the Sprint 4 tests together, which
is the regression check for the earlier sprints.

### 4.4 Run the simulation directly

```python
from cafe import plot_queue_length, simulate_busy_hours
from main import build_menu

menu = build_menu()
result = simulate_busy_hours(menu, initial_order_count=3, seed=4)

print("existing orders:", len(result.initial_orders))
print("new arrivals:", result.total_arrivals)
print("total orders:", result.total_orders)
print("completed:", result.total_completed)
print("peak queue:", result.peak_queue_length)
print("peak times:", result.peak_times_seconds)

plot_queue_length(result, output_path="docs/queue_simulation.png")
```

Custom rates can be supplied with the `arrival_rates` argument, for example:

```python
result = simulate_busy_hours(
    menu,
    open_hour=8,
    close_hour=12,
    arrival_rates={8: 4, 9: 8, 10: 14, 11: 7},
    seed=12,
)
```

## 5. Testing coverage

`tests/test_sprint4.py` checks:

- hourly arrival counts follow the supplied variable rates;
- existing orders are already waiting at opening;
- simulated orders go through the real `PreparationQueue`;
- urgent orders stay ahead of normal orders;
- queue lengths are sampled on a regular clock;
- peak windows and peak times are detected correctly;
- nearby peak windows are merged;
- an empty arrival plan produces no peak;
- invalid parameters raise clear errors;
- the live queue and menu are not modified by the simulation;
- the chart file is created and is not empty;
- the new menu command prints the formatted summary and calls the plotting function.

The full suite also reruns every Sprint 1-3 test, so earlier behavior is
protected against regressions.

## 6. Complexity summary

The detailed table is in `docs/complexity.md`. The important results are:

- generating arrivals: `O(H + A log A + A * (m + k))`;
- simulation event loop: `O((A + I) * n + S * n)` worst case;
- peak detection: `O(S)`;
- plotting: `O(S + P)`;
- space: `O(A + I + S + n)` for the simulation, plus the Matplotlib figure.

Here `H` is simulated hours, `A` new arrivals, `I` orders already waiting at
opening, `S` samples, `n` pending orders, `m` menu items, `k` order lines and
`P` peak windows. The simulation is event-driven, so it processes only arrivals,
completions and sample points
instead of iterating over every second of the day.

## 7. Presentation notes

A concise final demo can follow this order:

1. Show the main menu and explain that options 1-10 are the Sprint 1-3
   features.
2. Place an urgent and a normal order to show priority handling.
3. Cancel an order, restore it, and print the daily report.
4. Run option `[11]` and point out the lunch and evening arrival peaks in the
   printed table.
5. Open `docs/queue_simulation.png` and explain the blue queue line, the urgent
   line, and the red peak window annotation.
6. Mention that the simulation uses the same queue class, so it is an
   integration test of the whole project rather than a separate model.
7. Close with the complexity table: queue operations stay efficient, and the
   simulation is event-driven rather than a slow real-time loop.

## 8. Definition of done for Sprint 4

- [x] Busy-hour simulation with variable hourly arrival rates.
- [x] Simulated orders use the existing normal/urgent queue.
- [x] Queue length is recorded during the simulation.
- [x] Matplotlib chart shows queue length over time.
- [x] Peak busy windows are marked and annotated.
- [x] Sprint 4 automated tests pass.
- [x] Sprint 1-3 tests still pass.
- [x] Installation, execution and simulation design are documented.
- [x] Time and space complexity is documented.
- [x] Work is isolated on the `sprint-4-final` branch for review.
