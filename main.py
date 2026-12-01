
from cafe import Menu, Order, PreparationQueue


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


def place_order(menu, queue):
    menu.show()
    urgent = input("Urgent order? (y/n): ").strip().lower() == "y"
    order = Order(is_urgent=urgent)

    while True:
        item_id = read_int("Item # (0 to finish): ")
        if item_id == 0:
            break
        item = menu.find_item(item_id) if item_id is not None else None
        if item is None:
            print("No menu item with that number.")
            continue
        quantity = read_int("Quantity (default 1): ", 1)
        if quantity is None or quantity < 1:
            quantity = 1
        order.add_item(item, quantity)

    if not order.items:
        print("Order cancelled: no items.")
        return

    queue.add(order)
    position = queue.position(order.order_id)
    wait = (position - 1) * queue.average_prep_time()
    print(f"Order #{order.order_id} placed. Position: {position}, "
          f"estimated wait: {wait:g} min.")


def show_queue(queue):
    orders = queue.pending()   # copy: showing the queue does not change it
    if not orders:
        print("The queue is empty.")
        return
    for position, order in enumerate(orders, 1):
        kind = "urgent" if order.is_urgent else "normal"
        print(f"{position}. Order #{order.order_id} ({kind}): {order.items}")


def prepare_next(queue):
    if not queue.pending():
        print("No orders to prepare.")
        return
    prep_time = read_float(
        f"Preparation time in minutes (default {queue.DEFAULT_PREP_TIME}): ",
        queue.DEFAULT_PREP_TIME,
    )
    order = queue.complete_next(prep_time)
    print(f"Prepared Order #{order.order_id}. "
          f"Average prep time is now {queue.average_prep_time():g} min.")


def main():
    menu = build_menu()
    queue = PreparationQueue()

    while True:
        print("\n--- Cafe ---")
        print("  [1] Show menu")
        print("  [2] Place order")
        print("  [3] Show queue")
        print("  [4] Prepare next order")
        print("  [5] Exit")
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
            break
        else:
            print("Invalid option.")


if __name__ == "__main__":
    main()
