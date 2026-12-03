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

## Entering an order

After `[2] Place order` and the urgent question, type an item number and a quantity.
Press **Enter** (or type `0` / `done`) at the item prompt to finish. Three wrong entries in
a row also finish the order, so the program never loops forever.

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
[0] Exit
```

Preparation is a two-step process: starting an order records `start_time`, and
completing it records `finish_time`, so the report uses real durations.

## Run the tests

```text
python -m unittest discover -v
```

## Complexity

See `docs/complexity.md` for the Sprint 1, 2, and 3 time/space analysis.
