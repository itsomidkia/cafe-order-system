
import time


class OrderItem:
    def __init__(self, menu_item, quantity=1):
        if quantity < 1:
            raise ValueError("quantity must be at least 1")
        self.menu_item = menu_item
        self.quantity = quantity

    def total_price(self):
        return self.menu_item.price * self.quantity

    def __repr__(self):
        return f"{self.menu_item.name} x{self.quantity}"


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
        self.start_time = None     # باریستا در اسپرینت ۲ پر می‌کند
        self.finish_time = None    # باریستا در اسپرینت ۲ پر می‌کند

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

    def prep_time(self):
        # مدت آماده‌سازی؛ اگر هنوز تمام نشده None است
        if self.start_time is None or self.finish_time is None:
            return None
        return self.finish_time - self.start_time

    def __repr__(self):
        if self.is_urgent:
            kind = "urgent"
        else:
            kind = "normal"
        return f"Order #{self.order_id} ({kind}): {self.items}"
