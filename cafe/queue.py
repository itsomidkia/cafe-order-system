

class PreparationQueue:
    DEFAULT_PREP_TIME = 5      # minutes, used until we have enough real data
    MIN_COMPLETED = 3          # "enough" completed orders for an average

    def __init__(self):
        self.orders = []             # waiting orders (pending, not started)
        self.completed_orders = []   # every successfully completed order
        self.current = None          # order currently being prepared, if any
        self.completed_times = []    # real preparation durations in minutes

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
        # 1-based position in display order, or None if the order is not there.
        # An order currently being prepared occupies position 1.
        offset = 0
        if self.current is not None:
            if self.current.order_id == order_id:
                return 1
            offset = 1
        for i, order in enumerate(self.orders):
            if order.order_id == order_id:
                return i + 1 + offset
        return None

    def start_next(self, when=None):
        # Begin preparing the first pending order and record start_time.
        if self.current is not None or not self.orders:
            return None
        order = self.orders.pop(0)
        order.start_preparation(when)
        self.current = order
        return order

    def complete_current(self, when=None):
        # Finish the order being prepared, record finish_time and keep it.
        if self.current is None:
            return None
        order = self.current
        order.finish_preparation(when)
        self.current = None
        self.completed_orders.append(order)
        duration = order.order_time()
        if duration is not None:
            self.completed_times.append(duration / 60)
        return order

    def complete_next(self):
        # Convenience: start and complete in one call. Used by tests/scripts.
        if self.current is None and self.start_next() is None:
            return None
        return self.complete_current()

    def cancel(self, order_id):
        # Only pending, not-yet-started orders can be cancelled.
        for index, order in enumerate(self.orders):
            if order.order_id == order_id:
                if order.start_time is not None:
                    return None
                return self.orders.pop(index)
        return None

    def restore(self, order):
        # Put a cancelled order back in its correct priority position.
        # Returns the order on success, None when it cannot be restored.
        if order is None:
            return None
        if self.current is order or any(o is order for o in self.completed_orders):
            return None
        for existing in self.orders:
            if existing.order_id == order.order_id:
                return None
        order.start_time = None
        order.finish_time = None
        self.add(order)
        return order

    def average_prep_time(self):
        if len(self.completed_times) < self.MIN_COMPLETED:
            return self.DEFAULT_PREP_TIME
        return sum(self.completed_times) / len(self.completed_times)
