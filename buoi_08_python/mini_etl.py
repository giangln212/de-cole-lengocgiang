import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

import pandas as pd

RAW_DATA_DIR = Path(__file__).resolve().parent.parent / "raw_data"
VN_TZ = timezone(timedelta(hours=7))
MONEY_PATTERN = re.compile(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.0+)?")

def normalize_time(value: str) -> str:
  return datetime.fromisoformat(value.replace('Z', '+00:00')).astimezone(VN_TZ).strftime('%Y-%m-%d')

def normalize_price(value: str) -> int:
  value = value.strip().upper()
  if value.isdecimal():
    return int(value)
  if value.endswith("VND"):
    value = value[:-3].strip()
  if not MONEY_PATTERN.fullmatch(value):
    return None
  return int(value.replace(",", "").split(".", 1)[0])

def normalize_phone(value: str) -> str:
  phone = re.sub(r"[\s.-]+", "", value)

  phone = re.sub(r"^\+?84", "0", phone)
  if re.fullmatch(r"0[35789][0-9]{8}", phone):
    return phone
  else:
    return None

def normalize_city(value: str) -> str:
  return {"hcm": "tp hcm", "ho chi minh": "tp hcm", "hanoi": "ha noi"}.get(value, value)

def main() -> None:
  orders_raw = pd.read_csv(RAW_DATA_DIR / "orders_raw.csv", 
                           usecols=["order_id", "customer_id", "product_id",
                                "unit_price", "order_timestamp", "quantity",
                                "discount_pct", "status"])
  orders_raw["order_timestamp"] = pd.to_datetime(
    orders_raw["order_timestamp"],
    format="ISO8601",
    errors="coerce",
    utc=True
  )

  orders_clean = (
     orders_raw
     .sort_values("order_timestamp", na_position="first", kind="stable")
     .drop_duplicates(subset=["order_id"], keep="last")
     .reset_index(drop=True)
     )
  orders_clean["unit_price"] = orders_clean["unit_price"].map(normalize_price)

  customer_raw = pd.read_csv(RAW_DATA_DIR / "customers.csv", 
                           usecols=["customer_id", "city", "full_name"])
  customer_clean = customer_raw.copy()
  customer_clean["city"] = customer_clean["city"].map(normalize_city)

  product_raw = pd.read_csv(RAW_DATA_DIR / "products.csv", 
                           usecols=["product_id", "category", "category"])

  product_clean = product_raw.copy()
  product_clean['category'] = product_clean['category'].str.strip().str.title()
  
  orders_full = (
    orders_clean
    .merge(
        customer_raw,
        on="customer_id",
        how="left",
        validate="many_to_one"
    )
    .merge(
        product_clean,
        on="product_id",
        how="left",
        validate="many_to_one"
    )
  )

  paid = orders_full.loc[
    (orders_full["status"] == "PAID")
    & (orders_full["quantity"] > 0)
    & (orders_full["discount_pct"].between(0, 1))
  ].copy()
  paid["revenue"] = (paid["quantity"] * paid["unit_price"] * (1 - paid["discount_pct"])).round().astype("int64")
  top10_orders = (paid.sort_values(by=["revenue", "order_id"], ascending=[False, True]).head(10))

  print(top10_orders)

if __name__ == "__main__":
    main()
