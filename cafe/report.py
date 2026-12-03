

class DailyReport:
    def __init__(self, best_sellers, total_revenue, average_prep_seconds):
        self.best_sellers = best_sellers              # list of (name, quantity)
        self.total_revenue = total_revenue            # float
        self.average_prep_seconds = average_prep_seconds  # float or None


def best_selling_items(menu, completed_orders):
    # Quantities are counted in an array. The dictionary below only maps a
    # stable item id to its counter position; it is not the counter itself.
    item_ids = []
    item_names = []
    counts = []
    index_by_id = {}

    # Start with the current menu so positions follow menu positions.
    for menu_item in menu:
        if menu_item.item_id not in index_by_id:
            index_by_id[menu_item.item_id] = len(item_ids)
            item_ids.append(menu_item.item_id)
            item_names.append(menu_item.name)
            counts.append(0)

    # Completed orders only. Items removed from the menu get their own
    # historical slot instead of being assigned to another current item.
    for order in completed_orders:
        for order_item in order.items:
            item_id = getattr(order_item, "item_id", None)
            if item_id is None:
                item_id = order_item.menu_item.item_id
            index = index_by_id.get(item_id)
            if index is None:
                index = len(item_ids)
                index_by_id[item_id] = index
                item_ids.append(item_id)
                item_names.append(getattr(order_item, "name", order_item.menu_item.name))
                counts.append(0)
            counts[index] += order_item.quantity

    highest = 0
    for quantity in counts:
        if quantity > highest:
            highest = quantity
    if highest == 0:
        return []

    best = []
    for index, quantity in enumerate(counts):
        if quantity == highest:
            best.append((item_names[index], quantity))
    return best


def total_revenue(completed_orders):
    return sum(order.total_price() for order in completed_orders)


def average_prep_seconds(completed_orders):
    durations = []
    for order in completed_orders:
        duration = order.order_time()
        if duration is not None:
            durations.append(duration)
    if not durations:
        return None
    return sum(durations) / len(durations)


def build_daily_report(menu, completed_orders):
    # Read-only: nothing in menu or completed_orders is changed.
    return DailyReport(
        best_sellers=best_selling_items(menu, completed_orders),
        total_revenue=total_revenue(completed_orders),
        average_prep_seconds=average_prep_seconds(completed_orders),
    )


def print_daily_report(report):
    print("========== DAILY REPORT ==========")
    if report.best_sellers:
        first = True
        for name, quantity in report.best_sellers:
            label = "Best-selling item(s): " if first else "                      "
            print(f"{label}{name} ({quantity} sold)")
            first = False
    else:
        print("Best-selling item(s): No sales data")
    print(f"Total revenue:         ${report.total_revenue:.2f}")
    if report.average_prep_seconds is None:
        print("Average preparation:   No data")
    else:
        print(f"Average preparation:   {report.average_prep_seconds:.1f} seconds")
    print("==================================")
