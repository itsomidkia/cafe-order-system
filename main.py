
from cafe import Menu, Order


def main():
    menu = Menu()
    espresso = menu.add_item("Espresso", 3)
    latte = menu.add_item("Latte", 4.5)
    cake = menu.add_item("Cheesecake", 5.5)
    print("Menu:")
    menu.show()

    menu.remove_item(latte.item_id)
    print("\nAfter removing Latte:")
    menu.show()

    order = Order()
    order.add_item(espresso, 2)
    order.add_item(cake)
    print("\n" + str(order))
    print("Total price:", order.total_price())
    print("Total quantity:", order.total_quantity())


main()
