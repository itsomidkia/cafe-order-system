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
| `main.place_order` | O(n) | O(1) | queue position lookup dominates |

Urgent orders are stored before normal orders in one list, so `position` naturally counts
the urgent orders ahead of a normal order. Keeping the display order in the list means
showing the queue never has to remove or reorder anything.
