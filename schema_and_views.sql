select * from olist_db.customers;
USE olist_db;

1. Convert ID columns from TEXT to VARCHAR so they can be indexed/keyed
ALTER TABLE orders         MODIFY order_id VARCHAR(50) NOT NULL, MODIFY customer_id VARCHAR(50);
ALTER TABLE customers      MODIFY customer_id VARCHAR(50) NOT NULL, MODIFY customer_unique_id VARCHAR(50);
ALTER TABLE products       MODIFY product_id VARCHAR(50) NOT NULL;
ALTER TABLE sellers        MODIFY seller_id VARCHAR(50) NOT NULL;
ALTER TABLE order_items    MODIFY order_id VARCHAR(50) NOT NULL, MODIFY product_id VARCHAR(50), MODIFY seller_id VARCHAR(50);
ALTER TABLE order_payments MODIFY order_id VARCHAR(50) NOT NULL;
ALTER TABLE order_reviews  MODIFY review_id VARCHAR(50), MODIFY order_id VARCHAR(50) NOT NULL;

2. Add Primary Keys
ALTER TABLE orders        ADD PRIMARY KEY (order_id);
ALTER TABLE customers     ADD PRIMARY KEY (customer_id);
ALTER TABLE products      ADD PRIMARY KEY (product_id);
ALTER TABLE sellers       ADD PRIMARY KEY (seller_id);
ALTER TABLE order_items   ADD PRIMARY KEY (order_id, order_item_id);
ALTER TABLE order_reviews ADD PRIMARY KEY (order_id);
ALTER TABLE geolocation   ADD PRIMARY KEY (geolocation_zip_code_prefix);

3. Add Foreign Keys (builds the relational model for your ER diagram)
ALTER TABLE orders         ADD CONSTRAINT fk_orders_customer  FOREIGN KEY (customer_id) REFERENCES customers(customer_id);
ALTER TABLE order_items    ADD CONSTRAINT fk_items_order      FOREIGN KEY (order_id)    REFERENCES orders(order_id);
ALTER TABLE order_items    ADD CONSTRAINT fk_items_product    FOREIGN KEY (product_id)  REFERENCES products(product_id);
ALTER TABLE order_items    ADD CONSTRAINT fk_items_seller     FOREIGN KEY (seller_id)   REFERENCES sellers(seller_id);
ALTER TABLE order_payments ADD CONSTRAINT fk_payments_order   FOREIGN KEY (order_id)    REFERENCES orders(order_id);
ALTER TABLE order_reviews  ADD CONSTRAINT fk_reviews_order    FOREIGN KEY (order_id)    REFERENCES orders(order_id);


View 1: Customer RFM Segmentation
CREATE OR REPLACE VIEW vw_customer_rfm AS
WITH base AS (
    SELECT
        c.customer_unique_id,
        MAX(o.order_purchase_timestamp) AS last_purchase,
        COUNT(DISTINCT o.order_id) AS frequency,
        ROUND(SUM(p.payment_value), 2) AS monetary
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    JOIN order_payments p ON o.order_id = p.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
),
rfm_calc AS (
    SELECT
        customer_unique_id,
        DATEDIFF((SELECT MAX(order_purchase_timestamp) FROM orders), last_purchase) AS recency,
        frequency,
        monetary
    FROM base
),
rfm_scores AS (
    SELECT
        *,
        NTILE(5) OVER (ORDER BY recency DESC) AS r_score,
        NTILE(5) OVER (ORDER BY frequency ASC) AS f_score,
        NTILE(5) OVER (ORDER BY monetary ASC) AS m_score
    FROM rfm_calc
)
SELECT
    *,
    CASE
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal'
        WHEN r_score >= 4 AND f_score <= 2 THEN 'Recent / Promising'
        WHEN r_score <= 2 AND m_score >= 4 THEN 'At Risk (High Value)'
        WHEN r_score <= 2 AND f_score <= 2 THEN 'Hibernating / Lost'
        ELSE 'Regular'
    END AS customer_segment
FROM rfm_scores;

View 2: Delivery Performance vs. Review Scores
CREATE OR REPLACE VIEW vw_delivery_reviews AS
SELECT
    o.order_id,
    o.order_month,
    o.order_purchase_timestamp,
    o.delivery_days,
    o.delay_days,
    o.is_late,
    r.review_score,
    c.customer_state,
    c.customer_city
FROM orders o
JOIN order_reviews r ON o.order_id = r.order_id
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.order_status = 'delivered';


SELECT customer_segment, COUNT(*) AS customers, ROUND(SUM(monetary), 2) AS total_revenue
FROM vw_customer_rfm
GROUP BY customer_segment
ORDER BY total_revenue DESC;

SELECT is_late, COUNT(*) AS orders, ROUND(AVG(review_score), 2) AS avg_review
FROM vw_delivery_reviews
GROUP BY is_late;