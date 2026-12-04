# E-Commerce Operations & Customer Analytics (Olist Dataset)

End-to-end analytics pipeline built on the **Olist Brazilian E-Commerce Dataset** (~100K orders across 9 relational tables) using **Python**, **MySQL**, and **Power BI**.

## Tech Stack
- **Python (`pandas`, `SQLAlchemy`, `PyMySQL`):** Data cleaning, category translation, delivery feature engineering, and automated ETL into MySQL.
- **MySQL:** Relational schema with primary/foreign keys and analytical SQL views (`vw_customer_rfm`, `vw_delivery_reviews`).
- **Power BI:** Star schema with `Dim_Date`, custom DAX measures, and a 3-page interactive dashboard.

## Key Findings
- **Late Delivery Impact:** Late orders see a sharp drop in average customer review scores compared to on-time deliveries.
- **Revenue Concentration:** Top categories and key states (SP, RJ, MG) drive the majority of total revenue.
- **Customer Retention (RFM):** Segmented unique customers (`customer_unique_id`) into Champions, Loyal, Promising, Regular, At-Risk (High Value), and Hibernating groups to surface retention priorities.

## Dashboard Preview

### 1. Executive Overview
![Executive Overview](Screenshot%202026-12-04%20231705.png)

### 2. Delivery Performance & Review Impact
![Delivery & Reviews](Screenshot%202026-12-04%20231643.png)

### 3. Customer RFM Segmentation
![Customer RFM](Screenshot%202026-12-04%20231736.png)

## How to Run
1. Download the [Olist Brazilian E-Commerce Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) from Kaggle.
2. Set your MySQL password (`MYSQL_PASSWORD`) and run `python/olist_etl.py`.
3. Execute `sql/schema_and_views.sql` in MySQL Workbench.
4. Open `powerbi/olist_dashboard.pbix` in Power BI Desktop and refresh the data source.
