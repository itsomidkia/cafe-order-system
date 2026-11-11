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
