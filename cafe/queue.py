

class PreparationQueue:
    DEFAULT_PREP_TIME = 5      # minutes, used until we have enough real data
    MIN_COMPLETED = 3          # "enough" completed orders for an average

    def __init__(self):
        self.orders = []
        self.completed_times = []

    def add(self, order):
        if order.is_urgent:
            # place after existing urgent orders, but before every normal order
            index = 0
            while index < len(self.orders) and self.orders[index].is_urgent:
                index += 1
            self.orders.insert(index, order)
        else:
            self.orders.append(order)
        return order

    def pending(self):
        # a copy, so looking at the queue never changes it
        return list(self.orders)

    def position(self, order_id):
        # 1-based position in display order, or None if the order is not there
        for i, order in enumerate(self.orders):
            if order.order_id == order_id:
                return i + 1
        return None

    def complete_next(self, prep_time=DEFAULT_PREP_TIME):
        if not self.orders:
            return None
        order = self.orders.pop(0)
        self.completed_times.append(prep_time)
        return order

    def average_prep_time(self):
        if len(self.completed_times) < self.MIN_COMPLETED:
            return self.DEFAULT_PREP_TIME
        return sum(self.completed_times) / len(self.completed_times)
