# Cafe Ordering System

A small cafe order-management system built with custom array-based data
structures. Orders enter a preparation queue, urgent orders move ahead of normal
orders, and completed orders feed an end-of-day report.

## Features

- Array-backed menu with add/remove operations.
- Custom preparation queue with urgent-order priority.
- Cancel a pending order by ID (orders already in preparation cannot be cancelled).
- `CancelStack`: a custom array-based LIFO stack that keeps the last 5
  cancellations and supports restoring the most recent one.
- `completed_orders` keeps every finished order exactly once.
- Preparation timestamps are recorded automatically when preparation starts and
  finishes.
- Daily report with best-selling item(s) (counter array, historical items
  included), total revenue, and average preparation time.
- Busy-hours simulation with a variable hourly arrival rate. The simulation
  uses the same preparation queue, so urgent orders keep their priority.
- Matplotlib queue-length chart with peak busy windows marked and annotated.

## Entering an order

After `[2] Place order` and the urgent question, type an item number and a quantity.
Press **Enter** (or type `0` / `done`) at the item prompt to finish. Three wrong entries in
a row also finish the order, so the program never loops forever.

## Install dependencies

Only the Sprint 4 simulation chart needs an external library (Matplotlib).

```text
python -m pip install -r requirements.txt
```

The rest of the application uses only the Python standard library.

## Run the application

```text
python main.py
```

Main menu options:

```text
[1] Show menu
[2] Place order
[3] Show queue
[4] Prepare next order
[5] Complete current order
[6] Cancel order
[7] Restore last cancelled order
[8] Daily report
[9] Add menu item
[10] Remove menu item
[11] Simulate busy hours
[0] Exit
```

Preparation is a two-step process: starting an order records `start_time`, and
completing it records `finish_time`, so the report uses real durations.

## Busy-hours simulation (Sprint 4)

Option `[11]` simulates a full cafe day with a virtual clock, so no real waiting
is involved. The demo starts with three existing orders already waiting at
opening time, then adds new orders using a separate arrival count for each hour;
lunch and the evening coffee break are busier than the rest of the day. Every
simulated order is inserted into the normal `PreparationQueue`, which means
urgent orders still go ahead of normal orders.

The queue length is sampled once per simulated minute. The resulting chart is
saved to `docs/queue_simulation.png`; the busiest windows are shaded in red and
annotated with their peak time and queue length.

The simulation uses its own queue and does not change the live queue, completed
orders, cancellation stack, or menu. The default rates are defined in
`cafe/simulation.py`:

```python
from cafe import simulate_busy_hours
from main import build_menu

result = simulate_busy_hours(
    build_menu(),
    initial_order_count=3,
    seed=4,
)
print(result.total_orders, result.peak_queue_length)
```

See `docs/sprint4.md` for the full Sprint 4 explanation.

## Run the tests

```text
python -m unittest discover -v
```

## Complexity

See `docs/complexity.md` for the Sprint 1, 2, 3, and 4 time/space analysis.
