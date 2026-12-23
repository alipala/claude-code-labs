# Source-to-target mapping: orders

This document says how a row in a daily order file becomes a row in the `orders` table, and how `daily_sales` is calculated from it. When the code and this document disagree, this document is right.

```
data/incoming/orders_YYYY-MM-DD.csv  ->  stg_orders  ->  orders  ->  daily_sales
        source file                      staging        target      report
```

## Source file to staging

Every row of the file is copied to `stg_orders` as text, with no changes. Two columns are added: `source_file` (the file name) and `line_no` (the position of the row in the file).

## Staging to target

| Source column | Target column (`orders`) | Rule |
|---|---|---|
| `order_id` | `order_id` (integer, primary key) | Whole number. One row per order. |
| `order_date` | `order_date` (text) | Stored as ISO text, `YYYY-MM-DD`. The source writes `2026-12-01` or `01.12.2026` (day first). |
| `customer_id` | `customer_id` (text) | Copied. |
| `category` | `category` (text) | Lower case. |
| `quantity` | `quantity` (integer) | Whole number. |
| `amount` | `amount` (real) | The total of the order. The source writes `1250.50` or `1.250,50` (dot for thousands, comma for decimals). Empty becomes NULL. |
| `status` | `status` (text) | `completed` or `cancelled`. |
| (file name) | `source_file` (text) | The file the row came from. |

## Business rules

1. **One row per order.** When the same `order_id` arrives more than once, the row loaded last replaces the earlier one. Shops send a corrected row in a later file, for example when an order is cancelled.
2. **A load is safe to repeat.** Loading the same file twice gives the same tables as loading it once.
3. **An empty amount is allowed.** It means the amount is not known yet. It is stored as NULL, not as 0.
4. **Cancelled orders stay in `orders`.** They keep their status, so they can be counted and analysed.
5. **Revenue counts completed orders only.** A cancelled order adds nothing to `daily_sales`.

## The daily summary

`daily_sales` has one row per order date and category.

| Column | Meaning |
|---|---|
| `order_date` | The day of the orders, `YYYY-MM-DD`. |
| `category` | The product category. |
| `revenue` | The sum of `amount` over the completed orders of that day and category. |
| `order_count` | The number of completed orders of that day and category. |
| `avg_order_value` | `revenue` divided by the number of completed orders that have an amount. An order with an empty amount is not part of the average. |
