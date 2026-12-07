-- Run from the repository root with the SQLite CLI. See README.md.
.bail on
BEGIN;

.import --csv --schema temp raw_data/orders_raw.csv stg_orders
.import --csv --schema temp raw_data/products.csv stg_products

-- Reject ambiguous product matches before refreshing the report.
CREATE UNIQUE INDEX temp.stg_products_product_id ON stg_products (trim(product_id));

CREATE TABLE IF NOT EXISTS fct_daily_category_net_revenue (
    order_date TEXT NOT NULL,
    category TEXT NOT NULL,
    paid_order_count INTEGER NOT NULL,
    net_revenue_vnd INTEGER NOT NULL,
    PRIMARY KEY (order_date, category)
);

DELETE FROM fct_daily_category_net_revenue;

WITH source_orders AS (
    SELECT
        rowid AS source_row,
        trim(order_id) AS order_id,
        trim(product_id) AS product_id,
        datetime(trim(order_timestamp), '+0 seconds') AS order_at,
        upper(trim(status)) AS status,
        trim(quantity) AS quantity,
        upper(trim(unit_price)) AS price,
        trim(discount_pct) AS discount
    FROM temp.stg_orders
),
ranked_orders AS (
    SELECT
        order_at,
        product_id,
        status,
        quantity,
        price,
        discount,
        row_number() OVER (
            PARTITION BY order_id ORDER BY order_at DESC, source_row DESC
        ) AS version_rank
    FROM source_orders
    WHERE order_id <> '' AND order_at IS NOT NULL
),
paid_orders AS (
    SELECT
        date(order_at) AS order_date,
        product_id,
        quantity,
        replace(
            CASE WHEN price LIKE '%VND' THEN trim(substr(price, 1, length(price) - 3))
                 ELSE price END,
            ',', ''
        ) AS price_digits,
        discount
    FROM ranked_orders
    WHERE version_rank = 1 AND status = 'PAID' AND order_at < '2027-01-01'
),
valid_orders AS (
    SELECT
        order_date,
        product_id,
        CAST(quantity AS INTEGER) * CAST(price_digits AS INTEGER) AS gross_vnd,
        CAST(round(CAST(discount AS REAL) * 10000) AS INTEGER) AS discount_units
    FROM paid_orders
    WHERE quantity <> '' AND quantity NOT GLOB '*[^0-9]*'
      AND CAST(quantity AS INTEGER) > 0
      AND price_digits <> '' AND price_digits NOT GLOB '*[^0-9]*'
      AND discount GLOB '*[0-9]*' AND discount NOT GLOB '*[^0-9.]*'
      AND discount NOT LIKE '%.%.%'
      AND (instr(discount, '.') = 0 OR length(discount) - instr(discount, '.') <= 4)
      AND CAST(discount AS REAL) BETWEEN 0 AND 1
),
order_amounts AS (
    SELECT
        orders.order_date,
        lower(trim(products.category)) AS category,
        orders.gross_vnd * (10000 - orders.discount_units) AS scaled_net
    FROM valid_orders AS orders
    JOIN temp.stg_products AS products
      ON orders.product_id = trim(products.product_id)
    WHERE orders.product_id <> '' AND trim(products.category) <> ''
)
INSERT INTO fct_daily_category_net_revenue
    (order_date, category, paid_order_count, net_revenue_vnd)
SELECT
    order_date,
    category,
    count(*) AS paid_order_count,
    -- Round each order to whole VND, with ties rounded to the nearest even integer.
    sum(scaled_net / 10000 + CASE
        WHEN scaled_net % 10000 > 5000 THEN 1
        WHEN scaled_net % 10000 = 5000 THEN (scaled_net / 10000) % 2
        ELSE 0
    END) AS net_revenue_vnd
FROM order_amounts
GROUP BY order_date, category;

DROP TABLE temp.stg_orders;
DROP TABLE temp.stg_products;
COMMIT;
