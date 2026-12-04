import pandas as pd
from sqlalchemy import create_engine, text, URL

path = "E:/olist dataset/"

orders       = pd.read_csv(f"{path}olist_orders_dataset.csv")
order_items  = pd.read_csv(f"{path}olist_order_items_dataset.csv")
payments     = pd.read_csv(f"{path}olist_order_payments_dataset.csv")
reviews      = pd.read_csv(f"{path}olist_order_reviews_dataset.csv")
customers    = pd.read_csv(f"{path}olist_customers_dataset.csv")
products     = pd.read_csv(f"{path}olist_products_dataset.csv")
sellers      = pd.read_csv(f"{path}olist_sellers_dataset.csv")
geo          = pd.read_csv(f"{path}olist_geolocation_dataset.csv")
translations = pd.read_csv(f"{path}product_category_name_translation.csv")

# Quick null & shape check across all tables
tables = {
    "orders": orders, "order_items": order_items, "payments": payments,
    "reviews": reviews, "customers": customers, "products": products,
    "sellers": sellers, "geo": geo
}

for name, df in tables.items():
    print(f"{name:12} | rows: {len(df):7,} | nulls: {df.isna().sum().sum():6,} | dupes: {df.duplicated().sum()}")

# 1. Clean Orders & Engineer Delivery Metrics
date_cols = [
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date"
]

for col in date_cols:
    orders[col] = pd.to_datetime(orders[col], errors="coerce")

orders["delivery_days"] = (
    orders["order_delivered_customer_date"] - orders["order_purchase_timestamp"]
).dt.days

orders["delay_days"] = (
    orders["order_delivered_customer_date"] - orders["order_estimated_delivery_date"]
).dt.days

orders["is_late"] = (orders["delay_days"] > 0).astype(int)
orders["order_month"] = orders["order_purchase_timestamp"].dt.to_period("M").astype(str)

# 2. Translate & Format Product Categories
products = products.merge(translations, on="product_category_name", how="left")

products["category_english"] = (
    products["product_category_name_english"]
    .fillna("unknown")
    .str.replace("_", " ", regex=False)
    .str.title()
)

products = products.drop(columns=["product_category_name", "product_category_name_english"])

# 3. Handle Edge Cases (Payments, Reviews, Geolocation, Cities)
payments = payments[payments["payment_type"] != "not_defined"].copy()

reviews["review_creation_date"] = pd.to_datetime(reviews["review_creation_date"])
reviews = (
    reviews.sort_values("review_creation_date")
    .drop_duplicates(subset=["order_id"], keep="last")
)

geo_clean = (
    geo.groupby("geolocation_zip_code_prefix", as_index=False)
    .agg({
        "geolocation_lat": "mean",
        "geolocation_lng": "mean",
        "geolocation_city": "first",
        "geolocation_state": "first"
    })
)

customers["customer_city"] = customers["customer_city"].str.strip().str.title()
sellers["seller_city"] = sellers["seller_city"].str.strip().str.title()

# 4. Analytical Checks
delivery_reviews = (
    orders[orders["order_status"] == "delivered"]
    .merge(reviews[["order_id", "review_score"]], on="order_id", how="inner")
)

print("\n--- Late Delivery Impact on Review Scores ---")
print(
    delivery_reviews.groupby("is_late")["review_score"]
    .agg(order_count="count", avg_review="mean")
    .round(2)
)

cat_revenue = (
    order_items.merge(products[["product_id", "category_english"]], on="product_id", how="left")
    .groupby("category_english", as_index=False)
    .agg(total_revenue=("price", "sum"), total_items=("order_item_id", "count"))
    .sort_values("total_revenue", ascending=False)
    .head(10)
)
print("\n--- Top 10 Categories by Revenue ---")
print(cat_revenue)

monthly_trend = (
    orders[orders["order_status"] == "delivered"]
    .merge(payments.groupby("order_id", as_index=False)["payment_value"].sum(), on="order_id")
    .groupby("order_month", as_index=False)
    .agg(orders=("order_id", "nunique"), revenue=("payment_value", "sum"))
)
print("\n--- Last 12 Months Trend ---")
print(monthly_trend.tail(12))

snapshot_date = orders["order_purchase_timestamp"].max() + pd.Timedelta(days=1)

rfm = (
    orders[orders["order_status"] == "delivered"]
    .merge(customers[["customer_id", "customer_unique_id"]], on="customer_id")
    .merge(payments.groupby("order_id", as_index=False)["payment_value"].sum(), on="order_id")
    .groupby("customer_unique_id", as_index=False)
    .agg(
        recency=("order_purchase_timestamp", lambda x: (snapshot_date - x.max()).days),
        frequency=("order_id", "nunique"),
        monetary=("payment_value", "sum")
    )
)
print("\n--- RFM Summary ---")
print(rfm.describe().round(2))

# 5. Create Database (if needed) & Load Cleaned Tables into MySQL
server_url = URL.create(
    drivername="mysql+pymysql",
    username="root",
    password="you_password_here",
    host="localhost",
    port=3306,
)
with create_engine(server_url).connect() as conn:
    conn.execute(text("CREATE DATABASE IF NOT EXISTS olist_db"))

db_url = server_url.set(database="olist_db")
engine = create_engine(db_url)

clean_tables = {
    "orders": orders,
    "order_items": order_items,
    "order_payments": payments,
    "order_reviews": reviews,
    "customers": customers,
    "products": products,
    "sellers": sellers,
    "geolocation": geo_clean
}

print("\n--- Loading into MySQL ---")
for table_name, df in clean_tables.items():
    df.to_sql(table_name, con=engine, if_exists="replace", index=False, chunksize=5000)
    print(f"Loaded {table_name} ({len(df):,} rows)")

print("\nAll tables loaded into olist_db successfully.")