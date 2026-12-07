-- Run with sqlite3 from the repository root. Staging columns follow the CSV header order.
.bail on
BEGIN;

DROP TABLE IF EXISTS temp.orders_raw;
DROP TABLE IF EXISTS temp.products;
CREATE TEMP TABLE orders_raw (
    order_id TEXT, customer_id TEXT, product_id TEXT, quantity TEXT,
    unit_price TEXT, discount_pct TEXT, order_timestamp TEXT, status TEXT,
    channel TEXT, coupon_code TEXT
);
CREATE TEMP TABLE products (
    product_id TEXT, sku TEXT, product_name TEXT, category TEXT,
    unit_price_vnd TEXT, cost_price_vnd TEXT, tax_rate TEXT, is_active TEXT
);
.import --csv --skip 1 raw_data/orders_raw.csv orders_raw
.import --csv --skip 1 raw_data/products.csv products

DROP TABLE IF EXISTS main.fct_daily_category_net_revenue;
CREATE TABLE main.fct_daily_category_net_revenue (
    order_date TEXT NOT NULL,
    category TEXT NOT NULL,
    paid_order_count INTEGER NOT NULL,
    net_revenue_vnd NUMERIC NOT NULL,
    PRIMARY KEY (order_date, category)
);

WITH parsed_orders AS (
    SELECT
        rowid AS source_row,
        order_id,
        product_id,
        status,
        quantity,
        REPLACE(TRIM(REPLACE(TRIM(unit_price), 'VND', '')), ',', '') AS price,
        TRIM(discount_pct) AS discount,
        -- '+0 seconds' normalizes dates such as February 30 for validation.
        CASE WHEN DATETIME(order_timestamp, '+0 seconds') = order_timestamp
             THEN order_timestamp
        END AS valid_timestamp
    FROM temp.orders_raw
    WHERE TRIM(order_id) <> ''
),
ranked_orders AS (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY valid_timestamp DESC, source_row DESC
        ) AS version_rank
    FROM parsed_orders
),
paid_orders AS (
    SELECT
        DATE(valid_timestamp) AS order_date,
        product_id,
        CAST(quantity AS INTEGER) AS quantity,
        CAST(price AS INTEGER) AS unit_price_vnd,
        CAST(REPLACE(
            CASE
                WHEN INSTR(discount, '.') = 0 THEN discount || '00'
                WHEN LENGTH(discount) - INSTR(discount, '.') = 1 THEN discount || '0'
                ELSE discount
            END, '.', ''
        ) AS INTEGER) AS discount_points
    FROM ranked_orders
    WHERE version_rank = 1
      AND status = 'PAID'
      AND valid_timestamp IS NOT NULL
      AND quantity NOT GLOB '*[^0-9]*'
      AND CAST(quantity AS INTEGER) > 0
      AND price <> ''
      AND price NOT GLOB '*[^0-9]*'
      -- The source uses whole VND and discounts in increments of 0.01.
      AND (discount GLOB '[01]' OR discount GLOB '[01].[0-9]'
           OR discount GLOB '[01].[0-9][0-9]')
      AND CAST(discount AS REAL) BETWEEN 0 AND 1
),
product_categories AS (
    SELECT product_id, LOWER(TRIM(category)) AS category
    FROM temp.products
    WHERE TRIM(category) <> ''
    GROUP BY product_id
    HAVING COUNT(DISTINCT LOWER(TRIM(category))) = 1
)
INSERT INTO main.fct_daily_category_net_revenue
    (order_date, category, paid_order_count, net_revenue_vnd)
SELECT
    o.order_date,
    p.category,
    COUNT(*),
    -- Sum integer hundredths of VND before converting to VND.
    SUM(o.quantity * o.unit_price_vnd * (100 - o.discount_points)) / 100.0
FROM paid_orders AS o
JOIN product_categories AS p ON p.product_id = o.product_id
GROUP BY o.order_date, p.category;

COMMIT;
