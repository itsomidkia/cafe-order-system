
import time


class OrderItem:
    # One line of an order. The item id, name and unit price are snapshotted
    # when the order is placed, so historical orders stay correct even if the
    # menu item is later removed or changed.
    def __init__(self, menu_item, quantity=1):
        if quantity < 1:
            raise ValueError("quantity must be at least 1")
        self.menu_item = menu_item
        self.item_id = menu_item.item_id
        self.name = menu_item.name
        self.unit_price = menu_item.price
        self.quantity = quantity

    def total_price(self):
        return self.unit_price * self.quantity

    def __repr__(self):
        return f"{self.name} x{self.quantity}"


class Order:
    next_id = 1   # شماره‌ی سفارش بعدی (مشترک بین همه‌ی سفارش‌ها)

    def __init__(self, is_urgent=False, arrival_time=None):
        self.order_id = Order.next_id
        Order.next_id += 1
        self.items = []
        self.is_urgent = is_urgent
        if arrival_time is None:
            arrival_time = time.time()
        self.arrival_time = arrival_time
        self.start_time = None
        self.finish_time = None

    def add_item(self, menu_item, quantity=1):
        # O(1)
        order_item = OrderItem(menu_item, quantity)
        self.items.append(order_item)
        return order_item

    def total_price(self):
        # O(k) که k تعداد آیتم‌های سفارش است
        total = 0
        for order_item in self.items:
            total += order_item.total_price()
        return total

    def total_quantity(self):
        # O(k)
        total = 0
        for order_item in self.items:
            total += order_item.quantity
        return total

    def start_preparation(self, when=None):
        # Preparation can start only once, and only before it has finished.
        if self.start_time is not None or self.finish_time is not None:
            return False
        self.start_time = time.time() if when is None else when
        return True

    def finish_preparation(self, when=None):
        # Preparation can finish only after it has started, and only once.
        if self.start_time is None or self.finish_time is not None:
            return False
        self.finish_time = time.time() if when is None else when
        return True

    def order_time(self):
        # Duration in seconds between start and finish, or None if invalid.
        if self.start_time is None or self.finish_time is None:
            return None
        return self.finish_time - self.start_time

    def __repr__(self):
        if self.is_urgent:
            kind = "urgent"
        else:
            kind = "normal"
        return f"Order #{self.order_id} ({kind}): {self.items}"
