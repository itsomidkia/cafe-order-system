import os

from cafe import (
    CancelStack,
    Menu,
    Order,
    PreparationQueue,
    build_daily_report,
    format_clock,
    plot_queue_length,
    print_daily_report,
    simulate_busy_hours,
)


def read_int(prompt, default=None):
    raw = input(prompt).strip()
    if raw == "" and default is not None:
        return default
    try:
        return int(raw)
    except ValueError:
        return None


def read_float(prompt, default):
    raw = input(prompt).strip()
    if raw == "":
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    return value if value >= 0 else default


def build_menu():
    menu = Menu()
    menu.add_item("Tea", 2)
    menu.add_item("Water", 0)
    menu.add_item("Latte", 4.5)
    menu.add_item("Espresso", 3)
    menu.add_item("Cheesecake", 5.5)
    return menu


MAX_INVALID_ATTEMPTS = 3   # consecutive wrong inputs before we stop asking
FINISH_WORDS = ("", "0", "d", "done", "f", "finish", "q")   # all end the item list
EXIT_WORDS = ("0", "q", "quit", "exit")

SIMULATION_CHART_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "docs",
    "queue_simulation.png",
)
SIMULATION_EXISTING_ORDERS = 3


def parse_int(raw):
    # Returns an int, or None when the text is not a whole number.
    try:
        return int(raw.strip())
    except ValueError:
        return None


def ask_urgent():
    # Ask "urgent?" until we get a clear answer. Empty answer means "no".
    # After MAX_INVALID_ATTEMPTS unclear answers we assume "no" and move on,
    # so this can never loop forever.
    for _ in range(MAX_INVALID_ATTEMPTS):
        answer = input("Urgent order? (y/n, Enter = no): ").strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("", "n", "no"):
            return False
        print("Please answer y or n.")
    print("No clear answer, treating the order as normal.")
    return False


def ask_quantity():
    # Empty answer means 1. A wrong answer falls back to 1 with a message.
    raw = input("Quantity (Enter = 1): ").strip()
    if raw == "":
        return 1
    quantity = parse_int(raw)
    if quantity is None or quantity < 1:
        print("Invalid quantity, using 1.")
        return 1
    return quantity


def place_order(menu, queue):
    if len(menu) == 0:
        print("The menu is empty. Add a menu item first.")
        return
    menu.show()
    urgent = ask_urgent()

    # Collect the lines first; the Order (and its number) is created only
    # when there is at least one item, so cancelled attempts waste no number.
    lines = []                 # list of (menu_item, quantity)
    invalid_in_a_row = 0
    print("Type an item number to add it. Press Enter (or type 0 / done) to finish.")

    while True:
        raw = input("Item # (Enter = finish): ").strip().lower()
        item_id = parse_int(raw)
        if raw in FINISH_WORDS or item_id == 0:   # item_id == 0 covers ۰ and ٠
            break

        item = menu.find_item(item_id) if item_id is not None else None
        if item is None:
            invalid_in_a_row += 1
            print("No menu item with that number.")
            if invalid_in_a_row >= MAX_INVALID_ATTEMPTS:
                print("Too many invalid entries, finishing the order.")
                break
            continue

        invalid_in_a_row = 0
        quantity = ask_quantity()
        lines.append((item, quantity))
        print(f"Added {item.name} x{quantity}.")

    if not lines:
        print("Order cancelled: no items.")
        return

    order = Order(is_urgent=urgent)
    for item, quantity in lines:
        order.add_item(item, quantity)

    queue.add(order)
    position = queue.position(order.order_id)
    wait = (position - 1) * queue.average_prep_time()
    print(f"Order #{order.order_id} placed: {order.items} "
          f"(total ${order.total_price():.2f}).")
    print(f"Position: {position}, estimated wait: {wait:g} min.")


def show_queue(queue):
    current = queue.current
    orders = queue.pending()   # copy: showing the queue does not change it
    if current is None and not orders:
        print("The queue is empty.")
        return

    position = 1
    if current is not None:
        kind = "urgent" if current.is_urgent else "normal"
        print(f"{position}. Order #{current.order_id} ({kind}) "
              f"[preparing]: {current.items}")
        position += 1

    for order in orders:
        kind = "urgent" if order.is_urgent else "normal"
        print(f"{position}. Order #{order.order_id} ({kind}): {order.items}")
        position += 1


def prepare_next(queue):
    order = queue.start_next()
    if order is None:
        if queue.current is not None:
            print(f"Order #{queue.current.order_id} is already being prepared.")
        else:
            print("No orders to prepare.")
        return
    kind = "urgent" if order.is_urgent else "normal"
    print(f"Started preparing Order #{order.order_id} ({kind}).")


def complete_current(queue):
    order = queue.complete_current()
    if order is None:
        print("No order is currently being prepared.")
        return
    duration = order.order_time()
    print(f"Prepared Order #{order.order_id} in {duration:.1f} seconds. "
          f"Average prep time is now {queue.average_prep_time():g} min.")


def cancel_order(queue, cancel_stack):
    order_id = read_int("Order # to cancel: ")
    if order_id is None:
        print("Invalid order number.")
        return

    order = queue.cancel(order_id)
    if order is None:
        print(f"Order #{order_id} was not found or is no longer cancellable "
              "(it may be preparing or already completed).")
        return

    cancel_stack.push(order)
    print(f"Order #{order_id} cancelled. "
          f"({cancel_stack.size()} cancelled order(s) can be restored.)")


def restore_last_cancelled(queue, cancel_stack):
    order = cancel_stack.peek()
    if order is None:
        print("There are no cancelled orders to restore.")
        return

    restored = queue.restore(order)
    if restored is None:
        print(f"Order #{order.order_id} could not be restored. "
              "It remains in the cancellation stack.")
        return

    cancel_stack.pop()
    kind = "urgent" if restored.is_urgent else "normal"
    position = queue.position(restored.order_id)
    print(f"Restored Order #{restored.order_id} ({kind}). "
          f"Position: {position}.")


def daily_report(menu, queue):
    report = build_daily_report(menu, queue.completed_orders)
    print_daily_report(report)


def run_busy_hours_simulation(menu):
    if len(menu) == 0:
        print("The menu is empty. Add a menu item first.")
        return

    try:
        result = simulate_busy_hours(
            menu,
            initial_order_count=SIMULATION_EXISTING_ORDERS,
        )
    except ValueError as error:
        print(f"Could not run the simulation: {error}.")
        return

    width = 64
    inner_width = width - 4

    def border():
        return "+" + "-" * (width - 2) + "+"

    def row(text=""):
        return "| " + f"{text:<{inner_width}}" + " |"

    max_arrivals = max(result.hourly_arrivals.values(), default=0)
    busiest_hour = None
    if max_arrivals:
        busiest_hour = max(
            result.hourly_arrivals,
            key=result.hourly_arrivals.get,
        )

    print()
    print(border())
    print(row("CAFE BUSY-HOURS SIMULATION".center(inner_width)))
    print(border())
    stats = [
        ("Simulated day", f"{result.open_hour:02d}:00 - "
                          f"{result.close_hour:02d}:00"),
        ("Existing orders", str(len(result.initial_orders))),
        ("New arrivals", str(result.total_arrivals)),
        ("Total orders", str(result.total_orders)),
        ("Completed", str(result.total_completed)),
        ("Still waiting", str(result.remaining_pending)),
        ("In preparation", "1" if result.queue.current is not None else "0"),
        ("Peak queue length", f"{result.peak_queue_length} orders"),
    ]
    if busiest_hour is not None:
        stats.append(
            ("Busiest arrival hour",
             f"{busiest_hour:02d}:00 ({max_arrivals} orders)")
        )
    for label, value in stats:
        print(row(f"{label:<22}{value}"))
    print(border())

    print()
    print("  PEAK BUSY WINDOWS")
    if result.peak_periods:
        print(f"  {'Window':<20}{'Peak at':<12}{'Max queue':>10}")
        print("  " + "-" * (width - 4))
        for period in result.peak_periods:
            start = format_clock(period.start_seconds, result.open_hour)
            end = format_clock(period.end_seconds, result.open_hour)
            peak = format_clock(period.peak_time_seconds, result.open_hour)
            window = f"{start}-{end}"
            print(f"  {window:<20}{peak:<12}"
                  f"{period.peak_queue_length:>10}")
    else:
        print("  No busy peak was recorded.")

    print()
    print("  HOURLY ARRIVALS")
    print(f"  {'Hour':<9}{'Orders':>6}   Load")
    print("  " + "-" * (width - 4))
    for hour in sorted(result.hourly_arrivals):
        count = result.hourly_arrivals[hour]
        bar_length = 0
        if max_arrivals:
            bar_length = round(count / max_arrivals * 28)
        marker = " *" if count == max_arrivals and count > 0 else ""
        print(f"  {hour:02d}:00    {count:>4}{marker:<3}"
              f" {'#' * bar_length}")

    try:
        path = plot_queue_length(result, output_path=SIMULATION_CHART_PATH)
    except (RuntimeError, ValueError) as error:
        print(error)
        return

    print()
    print(f"  Chart saved to: {path}")
    print(border())


def add_menu_item(menu):
    name = input("Item name: ").strip()
    if not name:
        print("Item name can not be empty.")
        return

    raw_price = input("Price: ").strip()
    try:
        price = float(raw_price)
    except ValueError:
        print("Invalid price.")
        return
    if price < 0:
        print("Price can not be negative.")
        return

    try:
        item = menu.add_item(name, price)
    except ValueError as error:
        print(f"Could not add the item: {error}.")
        return
    print(f"Added menu item #{item.item_id}: {item.name} (${item.price:.2f}).")


def remove_menu_item(menu):
    menu.show()
    item_id = read_int("Item # to remove: ")
    if item_id is None:
        print("Invalid item number.")
        return

    try:
        removed = menu.remove_item(item_id)
    except KeyError:
        print(f"No menu item with number {item_id}.")
        return
    print(f"Removed menu item #{removed.item_id}: {removed.name}.")


def main():
    menu = build_menu()
    queue = PreparationQueue()
    cancel_stack = CancelStack()

    while True:
        print("\n--- Cafe ---")
        print("  [1] Show menu")
        print("  [2] Place order")
        print("  [3] Show queue")
        print("  [4] Prepare next order")
        print("  [5] Complete current order")
        print("  [6] Cancel order")
        print("  [7] Restore last cancelled order")
        print("  [8] Daily report")
        print("  [9] Add menu item")
        print("  [10] Remove menu item")
        print("  [11] Simulate busy hours")
        print("  [0] Exit")
        choice = input("Choose an option: ").strip()
        print()

        if choice == "1":
            menu.show()
        elif choice == "2":
            place_order(menu, queue)
        elif choice == "3":
            show_queue(queue)
        elif choice == "4":
            prepare_next(queue)
        elif choice == "5":
            complete_current(queue)
        elif choice == "6":
            cancel_order(queue, cancel_stack)
        elif choice == "7":
            restore_last_cancelled(queue, cancel_stack)
        elif choice == "8":
            daily_report(menu, queue)
        elif choice == "9":
            add_menu_item(menu)
        elif choice == "10":
            remove_menu_item(menu)
        elif choice == "11":
            run_busy_hours_simulation(menu)
        elif choice.lower() in EXIT_WORDS:
            break
        else:
            print("Invalid option.")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye.")
