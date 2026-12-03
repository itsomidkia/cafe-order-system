# Sprint 3: Order Cancellation, Recovery & Daily Reporting

## 1. Sprint Overview

This sprint extends the cafe order-management system with two features:

1. **Order cancellation and recovery:** A customer may cancel an order only while it is still waiting in the preparation queue. Cancelled orders are stored in a custom, array-based stack so the most recently cancelled order can be restored first.
2. **End-of-day reporting:** The cafe can generate a read-only daily report containing the best-selling menu item, total revenue, and average preparation time. Only completed orders contribute to these statistics.

The implementation must preserve the existing queue behavior, order priorities, menu-management features, and project coding conventions.

---

## 2. Prerequisites: Fixes Required from Sprint 2

Complete these fixes before implementing the new features.

- [ ] **Keep completed orders.** Add a `completed_orders` list to the order-management/queue component. Whenever an order is successfully marked as complete, append that order to this list. Do not discard it after completion.
- [ ] **Record preparation timestamps automatically.**
  - Set `start_time` when preparation actually begins.
  - Set `finish_time` when preparation is completed.
  - Calculate preparation duration from these timestamps. Do not ask the user to enter a preparation duration manually.
  - Use one consistent time representation throughout the project (for example, `datetime` values or Unix timestamps).
- [ ] **Add menu-management options.** Add `Add menu item` and `Remove menu item` options to the main menu if they are not already available.
- [ ] **Fix Git ignore configuration.** Rename `gitignore` to `.gitignore` and ensure `__pycache__/` and compiled Python files are ignored. Remove any already-tracked `__pycache__` directories/files from the repository.

### Prerequisite behavior

- An order enters `completed_orders` exactly once, when it is completed.
- An order that is pending or cancelled must not be added to `completed_orders`.
- Preparation timestamps must be set by the program at the appropriate state transitions, not supplied as manual duration input.

---

## 3. Functional Requirements

### 3.1. Custom cancellation stack

Create a custom class named `CancelStack`.

**Implementation constraints:**

- Implement the stack using a Python list (or another simple array-backed structure).
- Do not use a built-in stack abstraction, `collections.deque`, or a third-party stack library.
- The stack must provide these methods:

| Method | Required behavior |
|---|---|
| `push(order)` | Add an order to the top of the stack. |
| `pop()` | Remove and return the most recently pushed order. |
| `peek()` | Return the top order without removing it. |
| `is_empty()` | Return whether the stack contains no orders. |
| `size()` | Return the number of stored orders. |

**Complexity requirement:** `push`, `pop`, `peek`, `is_empty`, and `size` must each run in O(1) time, using the end of the underlying list as the top of the stack.

**Capacity limit:**

- Keep at most `N` cancelled orders, where `N` is a configurable constant (use `N = 5` by default).
- When a new order is pushed while the stack is full, discard the oldest stored cancellation before adding the new one.
- The top of the stack must always be the most recently cancelled order.

**Empty-stack behavior:**

- `pop()` and `peek()` must handle an empty stack safely.
- Use a consistent approach: either return `None` or raise a documented exception. The menu/controller must handle the chosen behavior without crashing.

### 3.2. Cancelling an order

Add a method with the interface:

```python
cancel(order_id)
```

to the existing preparation queue (or the class responsible for managing pending orders).

**Rules:**

- Search for the order by its ID among pending orders.
- If the order exists and has not started preparation, remove it from the queue.
- The remaining orders must retain their relative order. Removing an order from the middle shifts later elements one position toward the front.
- Return the removed order so the caller can store it in `CancelStack`.
- Every successfully cancelled order must be pushed onto `CancelStack` exactly once.
- Do not cancel an order that is already being prepared, has been completed, has already been cancelled, or does not exist.
- A failed cancellation must leave the queue and cancellation stack unchanged.

**Important state distinction:** An order is cancellable only while it is pending and waiting in the queue. Once preparation has started (`start_time` is set), it is no longer cancellable.

**Suggested result handling:** The queue method may return the order on success and `None` on failure. The menu/controller should display a clear, user-friendly message for either outcome.

### 3.3. Restoring the most recently cancelled order

Add a restore operation to the order-management logic and a corresponding main-menu option.

**Rules:**

1. If `CancelStack` is empty, display a clear message and do nothing.
2. Otherwise, retrieve the most recently cancelled order using LIFO behavior.
3. Reinsert that order into the pending preparation queue.
4. Preserve the queue's priority rules:
   - Urgent orders must be placed before all normal orders.
   - Normal orders must be placed after the existing urgent orders.
   - Preserve the relative order of orders already in the queue.
   - If the existing project defines an ordering rule within the same priority group (for example, FIFO), follow that rule.
5. The restored order must become pending again. It must not be added to `completed_orders`.

**Stack consistency:** Only remove an order from the cancellation stack when the restore operation can successfully put it back into the queue. A failed restore must not silently lose the cancelled order.

### 3.4. Cancellation and restore menu options

Add these options to the main menu:

- `Cancel order`
- `Restore last cancelled order`

**Cancel flow:**

1. Ask the user for the order ID.
2. Attempt to cancel the order.
3. If successful, push it onto `CancelStack` and confirm the cancellation.
4. If unsuccessful, explain that the order was not found or is no longer cancellable.

**Restore flow:**

1. Attempt to restore the most recently cancelled order.
2. If successful, display the restored order's ID and priority.
3. If the stack is empty, display a clear message.
4. Do not crash or change data when restoration is unavailable.

Keep input validation and user-facing messages consistent with the rest of the application.

---

## 4. End-of-Day Report

Add a `Daily report` option to the main menu.

The report must be calculated from the current menu and `completed_orders` data. Printing the report must be **read-only**: it must not remove, reorder, reset, or otherwise modify orders, menu items, timestamps, or totals.

### 4.1. Best-selling menu item

Calculate the total quantity sold for each menu item using a **counter array**, not a dictionary.

**Requirements:**

- Create a counter array whose positions correspond to the current menu positions.
- Initialize every counter to zero.
- Iterate through completed orders only.
- For each item in each completed order, add its ordered quantity to the corresponding counter.
- Do not count pending, currently-preparing, or cancelled orders.
- Identify the item (or items) with the highest quantity sold.
- If multiple items share the highest positive quantity, report all tied items.
- If there are no completed orders, or completed orders contain no countable menu items, report `No sales data`.

**Removed menu items and historical orders:**

A menu item may be removed after it has appeared in an older order. Historical completed orders must remain reportable.

- Do not delete or rewrite historical order details when a menu item is removed.
- Do not assume that a historical item's old menu index still identifies the same item in the current menu. Menu positions can change after removal.
- Use a stable item identifier (preferred) or another reliable reference to associate order-line items with menu items.
- If a sold item no longer exists in the current menu, include it in the report as a historical/removed item rather than assigning its quantity to a different current menu item.
- The counter-array requirement still applies to items represented in the report: establish a safe mapping from item identity to counter-array position for the report calculation. Do not use a dictionary as the sales counter.

If the existing project stores only menu indexes in order lines, update the data model so historical order lines retain a stable item ID and the item name (and, where needed, the price at the time of sale).

### 4.2. Total revenue

Calculate total revenue as:

```python
sum(order.total_price() for order in completed_orders)
```

**Requirements:**

- Include completed orders only.
- Exclude pending, currently-preparing, and cancelled orders.
- Use each order's `total_price()` method as the source of its total.
- Do not recalculate old orders using current menu prices. Historical order totals should reflect the prices charged when the order was placed.
- Display the result with a consistent currency format and a sensible number of decimal places.

### 4.3. Average preparation time

Calculate the average preparation duration across completed orders.

**Requirements:**

- Use each completed order's `order_time()` method.
- `order_time()` must derive the duration from `start_time` and `finish_time`.
- Include only completed orders with valid preparation timestamps.
- If there are no completed orders with valid durations, print `No data`.
- Display the average in a readable unit, such as seconds or minutes. Use the same unit consistently.
- Do not modify timestamps or order data while calculating the average.

### 4.4. Daily report output

The report must display:

1. **Best-selling item(s):** item name and quantity sold, or `No sales data`.
2. **Total revenue:** sum of completed-order totals.
3. **Average preparation time:** average completed-order preparation duration, or `No data`.

A suggested layout is:

```text
========== DAILY REPORT ==========
Best-selling item(s): Cappuccino (12 sold)
Total revenue:         245.50
Average preparation:  4.8 minutes
==================================
```

The exact formatting may follow the project's existing style, but all three metrics must be clearly labeled.

### 4.5. Daily report menu option

Add `Daily report` to the main menu.

- Selecting it calculates and prints the report.
- It must not clear or mutate any data.
- The program must handle an empty `completed_orders` list without crashing.

---

## 5. Expected Behavior and Acceptance Criteria

The implementation is accepted when all of the following are true.

### Cancellation

- [ ] Cancelling a pending order removes it from the queue.
- [ ] The remaining queue order is preserved.
- [ ] Cancelling a nonexistent order displays a clear message and changes nothing.
- [ ] Cancelling an order whose preparation has started is rejected and changes nothing.
- [ ] A successfully cancelled order is pushed onto the cancellation stack exactly once.

### Restoration

- [ ] The most recently cancelled order is restored first (LIFO).
- [ ] Restoring from an empty stack displays a message and changes nothing.
- [ ] A restored urgent order is inserted before all normal orders.
- [ ] Existing queue order and priority rules are preserved.
- [ ] A failed restoration does not remove the order from the cancellation stack.

### Daily report

- [ ] Only completed orders contribute to sales, revenue, and preparation-time statistics.
- [ ] Best-seller quantities use a counter array, not a dictionary.
- [ ] Tied best-selling items are all displayed.
- [ ] No completed orders produces `No sales data` and `No data` where appropriate.
- [ ] Removed menu items in historical orders are handled without corrupting item counts.
- [ ] Revenue equals the sum of `total_price()` across completed orders.
- [ ] Average preparation time uses `order_time()` across completed orders with valid timestamps.
- [ ] Printing the report does not modify any application data.

### Main menu and project hygiene

- [ ] `Cancel order`, `Restore last cancelled order`, and `Daily report` are accessible from the main menu.
- [ ] `Add menu item` and `Remove menu item` are available.
- [ ] `.gitignore` exists and excludes `__pycache__/` and compiled Python files.
- [ ] No `__pycache__` files remain tracked in the repository.

---

## 6. Manual Test Scenario

Run this scenario using the application's normal interface or a repeatable test script.

1. Start with an empty queue and an empty completed-orders list.
2. Place five orders, including two urgent orders and three normal orders. Use different menu items and quantities so the report can be checked manually.
3. Verify that urgent orders appear before normal orders.
4. Cancel two pending orders, in a known order.
5. Verify that both disappear from the queue and the other orders retain their relative order.
6. Restore once.
7. Verify that the second order cancelled (the most recently cancelled one) is restored.
8. Verify that the restored order is in the correct priority position.
9. Prepare and complete three orders.
10. Verify that each completed order has both `start_time` and `finish_time`, and that it appears exactly once in `completed_orders`.
11. Print the daily report.
12. Calculate the expected best seller, revenue, and average preparation duration by hand and compare them with the report.
13. Confirm that the still-pending order and the order still in the cancellation stack do not affect any report metric.
14. Print the report a second time and confirm that the results are unchanged.

Also test these edge cases separately:

- Cancel an order ID that does not exist.
- Attempt to cancel an order after preparation has started.
- Restore when the cancellation stack is empty.
- Cancel more than `N` orders and verify that the oldest cancellation is discarded.
- Create a tie for best-selling item.
- Generate a report with no completed orders.
- Remove a menu item after it has been included in an order, then complete that order and verify historical reporting.
- Attempt to restore an order when reinsertion is rejected or otherwise fails, and verify that it remains in the cancellation stack.

---

## 7. Complexity Analysis

Document the time and space complexity of every new or materially changed function in `docs/complexity.md`, under a heading named `Sprint 3`.

Use the following expected time complexities as a baseline:

| Operation | Expected time complexity | Notes |
|---|---:|---|
| `CancelStack.push` | O(1) | Fixed maximum capacity; dropping the oldest item must not require shifting the array. |
| `CancelStack.pop` | O(1) | Remove from the end of the underlying array. |
| `CancelStack.peek` | O(1) | Read the final element. |
| `CancelStack.is_empty` | O(1) | Check the current size. |
| `CancelStack.size` | O(1) | Return the current size. |
| `PreparationQueue.cancel` | O(n) | Search for the order and remove it while preserving order. |
| Restore/reinsert | O(n) | Find the correct priority position and insert while preserving order. |
| Best-seller count | O(c × k + m) | `c` = completed orders, `k` = average order lines/items examined per order, `m` = number of reportable menu/historical items. |
| Total revenue | O(c × k) | Sum each completed order's total; if `total_price()` is O(k). |
| Average preparation time | O(c) | Visit each completed order once; assumes `order_time()` is O(1). |

Also document space complexity:

- `CancelStack`: O(N), where `N` is the configured maximum number of retained cancellations.
- Cancellation: O(1) auxiliary space, excluding the existing queue storage.
- Restore: O(1) auxiliary space if insertion is in-place; the queue itself may require O(n) element movement.
- Best-seller calculation: O(m) for the counter array and item-to-position mapping.
- Revenue and average preparation time: O(1) auxiliary space.

If the actual implementation differs from these assumptions, document the real complexity and explain why.

---

## 8. Suggested Team Split

### Person A: Cancellation and restoration

- Implement `CancelStack`.
- Implement queue cancellation.
- Implement restore/reinsertion with priority handling.
- Add the cancellation and restore main-menu options.
- Add focused tests for stack, cancellation, and restoration behavior.

### Person B: Prerequisites and reporting

- Implement `completed_orders` and preparation timestamps.
- Fix menu-management options and Git ignore configuration.
- Implement best-seller, revenue, and average preparation-time calculations.
- Add the daily report main-menu option.
- Document Sprint 3 complexity in `docs/complexity.md`.
- Add focused tests for report calculations and edge cases.

### Integration responsibility

Both team members must agree on the order data model, order states, stable menu-item identity, and method names before integrating their branches. Test the complete application together after merging.

---

## 9. Implementation Constraints and Quality Requirements

- Follow the existing project's class structure, naming conventions, and code style.
- Reuse existing order, menu, and queue methods where appropriate instead of duplicating business logic.
- Do not use a dictionary for the best-seller counter.
- Do not use `collections.deque` or a built-in stack abstraction for `CancelStack`.
- Keep business logic separate from input/output code where the existing architecture allows it.
- Validate user input and handle invalid IDs or unavailable actions gracefully.
- Avoid changing unrelated Sprint 2 behavior.
- Add or update tests for normal cases, boundary cases, and failure cases.
- Ensure all new functions and materially changed functions have time and space complexity documented.

---

## 10. Definition of Done

Sprint 3 is complete when:

- [ ] All Sprint 2 prerequisites are fixed.
- [ ] `CancelStack` is a custom array-based class with O(1) core stack operations and a maximum capacity of `N`.
- [ ] Pending orders can be cancelled by ID without disturbing the order of the remaining queue.
- [ ] The most recently cancelled order can be restored with the correct priority placement.
- [ ] The main menu provides `Cancel order`, `Restore last cancelled order`, and `Daily report`.
- [ ] The report correctly displays best-selling item(s), total revenue, and average preparation time.
- [ ] All specified edge cases are handled.
- [ ] The manual test scenario passes, and its report values match hand calculations.
- [ ] Automated tests (if the project has a test suite) pass.
- [ ] `docs/complexity.md` contains a `Sprint 3` section documenting time and space complexity.
- [ ] The repository is clean of tracked Python cache files and uses `.gitignore` correctly.
