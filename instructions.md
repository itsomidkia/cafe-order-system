## Overview

In this sprint, we want to improve the customer experience by making the order queue more visible and informative.

After placing an order, customers should be able to see their position in the queue and get an estimate of how long they will have to wait.

We also want to add an option to the main menu that allows the cafe to display all pending orders.

## Tasks

- [ ] Add a **"Show Queue"** option to the main menu in `main.py`.
- [ ] Display all pending orders in the correct order without removing them from the queue.
- [ ] Add a function to find the position of a specific order in the queue.
- [ ] After a customer places an order, display their queue position and estimated waiting time.
- [ ] Give urgent orders priority over normal orders.
- [ ] Calculate the estimated waiting time based on the number of orders ahead and the average preparation time.
- [ ] Use a default preparation time (e.g. 5 minutes) until enough completed orders are available to calculate an average.

## Expected Behavior

- Urgent orders should always appear before normal orders.
- A normal order's position must include all urgent orders ahead of it.
- Displaying the queue should not change or remove any orders.
- Customers should receive their position and estimated waiting time immediately after placing an order.
- The estimated waiting time should be calculated as:

  `Number of orders ahead × Average preparation time`

## Definition of Done

This sprint will be considered complete when:

- The main menu includes a working "Show Queue" option.
- The queue displays urgent orders first, followed by normal orders.
- The program correctly calculates and displays each customer's position.
- The program displays an estimated waiting time after every new order.
- The time complexity of every new function is documented in `docs/complexity.md`.