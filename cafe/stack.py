

class CancelStack:
    # Array-based LIFO stack with a fixed capacity. The array is used as a
    # ring buffer: when it is full, the new order overwrites the oldest one
    # without shifting any elements.
    DEFAULT_CAPACITY = 5

    def __init__(self, capacity=DEFAULT_CAPACITY):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self.capacity = capacity
        self.items = [None] * capacity
        self.top = -1          # index of the most recently pushed order
        self.count = 0

    def push(self, order):
        # O(1): overwriting the oldest slot is also O(1).
        self.top = (self.top + 1) % self.capacity
        self.items[self.top] = order
        if self.count < self.capacity:
            self.count += 1
        return order

    def pop(self):
        # O(1); returns None when the stack is empty.
        if self.count == 0:
            return None
        order = self.items[self.top]
        self.items[self.top] = None
        self.top = (self.top - 1) % self.capacity
        self.count -= 1
        return order

    def peek(self):
        # O(1); returns None when the stack is empty.
        if self.count == 0:
            return None
        return self.items[self.top]

    def is_empty(self):
        return self.count == 0

    def size(self):
        return self.count
