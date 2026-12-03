import math


class MenuItem:
    def __init__(self, item_id, name, price, time=0):
        if not isinstance(name, str) or name.strip() == "":
            raise ValueError("name can not be empty")
        if isinstance(price, bool) or not isinstance(price, (int, float)):
            raise ValueError("price must be a number")
        if not math.isfinite(price):
            raise ValueError("price must be a finite number")
        if price < 0:
            raise ValueError("price can not be negative")
        self.item_id = item_id
        self.name = name.strip()
        self.price = price
        self.time = time        #in minutes

    def __repr__(self):
        return f"{self.item_id}. {self.name} - {self.price}"

    def __str__(self):
        return f"#{self.item_id}  {self.name:<12} ${self.price:.2f}"


class Menu:
    def __init__(self, capacity=5):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self.items = [None] * capacity   
        self.count = 0                   
        self.next_id = 1                 

    def __len__(self):
        return self.count

    def __iter__(self):
        for i in range(self.count):
            yield self.items[i]

    def capacity(self):
        return len(self.items)

    def is_full(self):
        return self.count == len(self.items)

    def get_item(self, index):
        # دسترسی با اندیس: O(1)
        if index < 0 or index >= self.count:
            raise IndexError("index out of range")
        return self.items[index]

    def add_item(self, name, price, time=0):
        # افزودن به انتها: O(1) سرشکن، در بدترین حالت O(n) چون آرایه پر است
        if self.is_full():
            self.grow()
        new_item = MenuItem(self.next_id, name, price, time)
        self.next_id += 1
        self.items[self.count] = new_item
        self.count += 1
        return new_item

    def grow(self):
        # ظرفیت را دو برابر می‌کنیم و آیتم‌ها را کپی می‌کنیم: O(n)
        bigger = [None] * (len(self.items) * 2)
        for i in range(self.count):
            bigger[i] = self.items[i]
        self.items = bigger

    def find_index(self, item_id):
        # جستجوی خطی: O(n). اگر نبود -1 برمی‌گردد
        for i in range(self.count):
            if self.items[i].item_id == item_id:
                return i
        return -1

    def find_item(self, item_id):
        index = self.find_index(item_id)
        if index == -1:
            return None
        return self.items[index]

    def remove_item(self, item_id):
        # حذف: اول پیدا می‌کنیم، بعد بقیه را یک خانه به چپ می‌بریم: O(n)
        index = self.find_index(item_id)
        if index == -1:
            raise KeyError(f"item {item_id} not found")
        removed = self.items[index]
        for i in range(index, self.count - 1):
            self.items[i] = self.items[i + 1]
        self.items[self.count - 1] = None
        self.count -= 1
        return removed

    def show(self):
        print("Menu:")
        if self.count == 0:
            print("  (empty)")
            return
        for item in self:
            print("  " + str(item))
