# Complexity Analysis - Sprint 1

n = number of menu items, k = number of items in one order.

| Operation | Time | Space | Reason |
|---|---|---|---|
| `Menu.get_item` | O(1) | O(1) | direct index into the array |
| `Menu.add_item` | O(1) amortized, O(n) worst case | O(1) | when the array is full it grows (doubling) |
| `Menu.grow` | O(n) | O(n) | new array, copy n items |
| `Menu.find_index` / `find_item` | O(n) | O(1) | linear search in an unsorted array |
| `Menu.remove_item` | O(n) | O(1) | search O(n) + shift up to n-1 items |
| `Order.add_item` | O(1) | O(1) | append to the order's item list |
| `Order.total_price` / `total_quantity` | O(k) | O(1) | one pass over the order items |

## Why double the capacity?
If the array grew by a fixed number of cells each time, n additions would cost O(n^2) in total.
With doubling the copies are 1 + 2 + 4 + ... + n/2 < n, so n additions cost O(n) in total,
which is O(1) amortized per addition.

# Complexity Analysis - Sprint 2

n = number of pending orders, m = number of completed orders used for the average.

| Operation | Time | Space | Reason |
|---|---|---|---|
| `PreparationQueue.add` (normal) | O(1) | O(1) | append to the end of the list |
| `PreparationQueue.add` (urgent) | O(n) | O(1) | scan past urgent orders, then insert |
| `PreparationQueue.pending` | O(n) | O(n) | returns a copy, so the queue is unchanged |
| `PreparationQueue.position` | O(n) | O(1) | linear scan; urgent orders are already first |
| `PreparationQueue.complete_next` | O(n) | O(1) | `pop(0)` shifts the remaining orders left |
| `PreparationQueue.average_prep_time` | O(m), O(1) before `MIN_COMPLETED` | O(1) | sum of collected prep times; default 5 until 3 are recorded |
| `main.show_queue` | O(n) | O(n) | iterates the copy returned by `pending` |
| `main.place_order` | O(n + t*(m + 1)) | O(t) | queue position lookup is O(n); each of t typed lines costs one menu search O(m) |

Urgent orders are stored before normal orders in one list, so `position` naturally counts
the urgent orders ahead of a normal order. Keeping the display order in the list means
showing the queue never has to remove or reorder anything.

# Complexity Analysis - Sprint 3

n = number of pending orders, c = number of completed orders, k = number of lines in
one order, m = number of reportable menu/historical items, N = CancelStack capacity.

## Cancellation stack

| Operation | Time | Space | Reason |
|---|---|---|---|
| `CancelStack.push` | O(1) | O(1) | ring-buffer write at `(top + 1) % N`; when full the oldest slot is overwritten, no shifting |
| `CancelStack.pop` | O(1) | O(1) | remove from the current top slot |
| `CancelStack.peek` | O(1) | O(1) | read `items[top]` |
| `CancelStack.is_empty` | O(1) | O(1) | compare `count` with 0 |
| `CancelStack.size` | O(1) | O(1) | return `count` |
| `CancelStack` overall | - | O(N) | fixed array of N slots plus two indexes |

The stack uses the end of the logical sequence as its top. Capacity overflow does not
shift the array: the write index wraps around and replaces the oldest cancellation.

## Cancellation and restoration

| Operation | Time | Space | Reason |
|---|---|---|---|
| `PreparationQueue.cancel` | O(n) | O(1) | linear search plus `list.pop(index)` which shifts at most n-1 orders |
| `PreparationQueue.restore` | O(n) | O(1) | duplicate check O(n), then `add`: O(1) for normal, O(n) for urgent insertion |
| `PreparationQueue.start_next` | O(n) | O(1) | `pop(0)` shifts the remaining pending orders |
| `PreparationQueue.complete_current` | O(1) | O(1) | append to `completed_orders` and `completed_times` |
| `PreparationQueue.complete_next` | O(n) | O(1) | `start_next` dominates |
| `Order.start_preparation` / `finish_preparation` | O(1) | O(1) | set one timestamp |
| `Order.order_time` | O(1) | O(1) | subtract two timestamps |
| `PreparationQueue.average_prep_time` | O(c) | O(1) | sum the recorded durations; O(1) before `MIN_COMPLETED` |

Cancellation only touches the pending list. An order that has started preparation lives
in `current`, so it is never found by `cancel`. Removing a pending order preserves the
relative order of the remaining orders.

## Daily report

| Operation | Time | Space | Reason |
|---|---|---|---|
| `best_selling_items` | O(m + c * k) | O(m) | build m counters, then visit each line of each completed order |
| `total_revenue` | O(c * k) | O(1) | sum `order.total_price()`; each total is O(k) |
| `average_prep_seconds` | O(c) | O(1) | one `order_time()` call per completed order |
| `build_daily_report` | O(m + c * k) | O(m) | combines the three calculations |
| `print_daily_report` | O(b) | O(1) | b = number of best-selling (tied) items |

The sales counter is an array. A dictionary is used only as an item-id-to-array-index
map, which keeps the counting pass at O(c * k) instead of scanning the item array for
every order line. Current menu items occupy the first positions; items that were sold
and later removed get their own appended historical slots, so their quantities are
never assigned to another current menu item. Revenue uses the snapshotted unit price in
each `OrderItem`, so historical totals do not depend on the current menu.

The report builds new arrays and only reads application data. It does not remove,
reorder, reset or modify orders, menu items, timestamps or totals.

## Order entry input (`main.place_order`)

t = number of item lines typed by the user, m = number of menu items.

| Operation | Time | Space | Reason |
|---|---|---|---|
| `main.parse_int` | O(1) | O(1) | one `int()` conversion of a short text |
| `main.ask_urgent` | O(1) | O(1) | at most `MAX_INVALID_ATTEMPTS` (3) prompts |
| `main.ask_quantity` | O(1) | O(1) | one prompt, one conversion |
| `main.place_order` input loop | O(t * m) | O(t) | one `Menu.find_item` per typed line; lines are kept in a list until the order is built |

The item loop ends on Enter or `0`, and also after `MAX_INVALID_ATTEMPTS` wrong entries in a
row, so the program can never ask for items forever.

# Complexity Analysis - Sprint 4

H = simulated hours (`close_hour - open_hour`), A = new arriving orders,
I = orders already waiting at opening (`initial_order_count`), S = number of queue
samples, n = pending orders in the queue, m = menu items, k = lines in one order,
P = number of detected peak windows.

## Busy-hours simulation

| Operation | Time | Space | Reason |
|---|---|---|---|
| `_make_order` | O(m + k) | O(k) | copies the menu for random sampling, then appends up to k lines |
| initial orders | O(I * (m + k)) | O(I * k) | creates I orders at opening time before hourly arrivals |
| `_build_arrivals` | O(H + A log A + A * (m + k)) | O(A + H) | builds A orders, then sorts their arrival times |
| `default_prep_seconds` | O(k) | O(1) | `total_quantity()` visits the order lines |
| `simulate_busy_hours` event loop | O((A + I) * n + S * n) worst case | O(A + I + S + n) | each order is queued once; `start_next` may shift the pending list; each sample counts the pending orders |
| `find_peak_periods` | O(S) | O(P) | one scan for threshold windows plus one merge scan |
| `format_clock` | O(1) | O(1) | arithmetic on one timestamp |
| `simulate_busy_hours` overall | O(H + A log A + (A + I) * (m + k) + (A + I + S) * n) | O(A + I + S + n) | combination of the steps above |

The simulation advances a virtual clock; it never calls `time.sleep`. The event loop jumps
between the next arrival, the next preparation completion, and the next sample boundary.
Because every event time moves the clock forward, the loop performs O(A + I + S) event
iterations. Sampling reads the pending list, and `PreparationQueue.start_next` uses
`pop(0)`, so both contribute a factor of n in the worst case. For the default cafe day
these values are small (about 174 new arrivals, 3 existing orders and 841 samples).

Space is dominated by the arrival list, the sample list and the queue. The chart itself is
not stored in the result; only the compact sample objects are kept.

## Queue-length chart

| Operation | Time | Space | Reason |
|---|---|---|---|
| `plot_queue_length` | O(S + P) | O(S) | one point per sample, one shaded span per peak, plus the Matplotlib figure |
| saving the figure | O(S) | O(S) | the renderer writes the series and annotations to an image |

Matplotlib is imported lazily, so `main.py`, the Sprint 1-3 features and the simulation
logic keep working when the plotting dependency is not installed. If the chart is requested
without Matplotlib, the program prints an installation hint instead of crashing.
