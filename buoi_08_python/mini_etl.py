from pathlib import Path
import pandas as pd
import re
import sqlite3

RAW_DATA_PATH = Path(__file__).resolve().parent.parent / "raw_data"
DB_PATH = Path(__file__).resolve().parent / "globalmart.db"
CITY_ALIASES = {"hcm": "tp hcm", "ho chi minh": "tp hcm", "hanoi": "ha noi"}
MONEY_PATTERN = re.compile(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.0+)?")

# Hàm làm sạch bảng products
def clean_product(raw: pd.DataFrame) -> pd.DataFrame:
  result = raw[["product_id", "product_name",
                "category", "is_active"]].copy()

  result["is_active"] = result["is_active"].astype(str).str.strip().str.lower() == 'true'
  result = result[result["is_active"]]
  result["category"] = result["category"].str.strip().str.title()

  return result

# Hàm làm sạch bảng customer
def clean_customer(raw: pd.DataFrame) -> pd.DataFrame:
  result = raw.copy()

  result["full_name"] = result["full_name"].str.strip().str.title()
  result["city"] = result["city"].str.strip().str.lower().replace(CITY_ALIASES).str.upper()
  result["phone"] = result["phone"].map(normalize_phone)

  return result


def normalize_phone(value: str) -> str:
  phone = re.sub(r"[\s.-]+", "", value.strip())

  phone = re.sub(r"^\+?84", "0", phone)
  if re.fullmatch(r"0[35789][0-9]{8}", phone):
      return phone
  else:
      return None

# Hàm làm sạch bảng order và loại bỏ đơn trùng
def clean_order(raw: pd.DataFrame) -> pd.DataFrame:
  result = raw[["order_id", "customer_id", "product_id", "unit_price",
                "order_timestamp", "quantity", "discount_pct", "status"]].copy()

  result["order_timestamp"] = pd.to_datetime(
      result["order_timestamp"],
      format="ISO8601",
      errors="coerce",
      utc=True
  )

  result = (
      result
      .sort_values("order_timestamp", na_position="first", kind="stable")
      .drop_duplicates(subset=["order_id"], keep="last")
      .reset_index(drop=True)
  )
  
  result["unit_price"] = result["unit_price"].map(normalize_price)
  result["status"] = result["status"].str.strip().str.upper()

  return result

def normalize_price(value: str) -> int:
  value = value.strip().upper()
  if value.isdecimal():
    return int(value)
  if value.endswith("VND"):
    value = value[:-3].strip()
  if not MONEY_PATTERN.fullmatch(value):
    return None
  return int(value.replace(",", "").split(".", 1)[0])

def validate(order: pd.DataFrame, customer_ids: set[str]) -> tuple[str]:
  errors = []
  
  # 1. Kiểm tra quantity là số nguyên dương
  if (
    pd.isna(order.quantity)
    or order.quantity <= 0
    or order.quantity % 1 != 0
  ):
    errors.append("INVALID_QUANTITY")

  # 2. Kiểm tra discount_pct thuộc đoạn [0, 1]
  if (
    pd.isna(order.discount_pct)
    or not 0 <= order.discount_pct <= 1
  ):
    errors.append("INVALID_DISCOUNT")

  # 3. Kiểm tra order_timestamp hợp lệ và không vượt năm 2026
  if (
    pd.isna(order.order_timestamp)
    or order.order_timestamp.year > 2026
  ):
    errors.append("INVALID_TIMESTAMP")

  # 4. Kiểm tra customer_id tồn tại trong customers
  if order.customer_id not in customer_ids:
    errors.append("CUSTOMER_NOT_FOUND")

  return errors


# Hàm tìm k đơn hàng liên tiếp có tổng doanh thu lớn nhất trong danh sách
def peak_fixed_sliding_window(series: list[int], k: int) -> tuple[int, int]:
  if k <= 0 or k > len(series):
    raise ValueError("Invalid window size")

  current_sum = sum(series[i] for i in range(k))

  max_sum = current_sum
  start_index = 0

  for i in range(k, len(series)):
    current_sum += series[i] - series[i - k]

    if current_sum > max_sum:
      max_sum = current_sum
      start_index = i - k + 1

  return max_sum, start_index      

# Hàm tìm số đơn liên tiếp đạt doanh thu target
def shortest_burst_dynamic_window(series: list[int], target: int) -> int | None:
  if target <= 0:
    raise ValueError("Target must be positive")

  left = 0
  current_sum = 0
  min_length = len(series) + 1

  for right in range(len(series)):
    current_sum += series[right]

    # Thu hẹp cửa sổ khi đã đạt doanh thu mục tiêu
    while current_sum >= target:
      min_length = min(min_length, right - left + 1)

      current_sum -= series[left]
      left += 1

  return min_length if min_length <= len(series) else None  

# Hàm đếm số cặp có target_sum thỏa mãn
def count_pairs_two_pointers(sorted_unique: list[int], target_sum: int) -> int:
  left = 0
  right = len(sorted_unique) - 1
  count = 0

  while left < right:
    current_sum = sorted_unique[left] + sorted_unique[right]

    if current_sum == target_sum:
      count += 1
      left += 1
      right -= 1

    elif current_sum < target_sum:
      left += 1

    else:
      right -= 1

  return count
  

def load_all_csv_to_sqlite(
  raw_data_path: Path,
  db_path: Path,
) -> None:
  # Bước 1: Xóa database cũ nếu tồn tại
  if db_path.exists():
    db_path.unlink()
    print(f"Deleted old database: {db_path.name}")

  # Bước 2: Mở kết nối và tự động tạo database mới
  conn = sqlite3.connect(db_path)
  print(f"Connected to database: {db_path.name}")

  # Bước 3: Khai báo danh sách bảng và file CSV
  tables = {
      "raw_products": "products.csv",
      "raw_customers": "customers.csv",
      "raw_orders": "orders_raw.csv",
  }

  try:
    with conn:
      conn.execute("BEGIN")

      # Bước 4: Đọc CSV và nạp dữ liệu
      for table_name, file_name in tables.items():
        df = pd.read_csv(
          raw_data_path / file_name,
          dtype=str,
          keep_default_na=False,
        )

        total_rows = load_to_sqlite(conn, df, table_name)

        print(f"{table_name}: {total_rows:,} rows")

    print("Load SQLite successfully!")

  finally:
    # Bước 5: Đóng kết nối
    conn.close()
    print("Database connection closed.")

def load_to_sqlite(
    conn: sqlite3.Connection,
    df: pd.DataFrame,
    table_name: str,
) -> int:
  """Create a raw SQLite table and load a DataFrame using iterrows."""
  allowed_tables = {"raw_products", "raw_customers", "raw_orders"}

  if table_name not in allowed_tables:
    raise ValueError(f"Invalid table name: {table_name}")

  cursor = conn.cursor()

  # Lấy danh sách cột
  columns = [
    '"' + col.replace('"', '""') + '"'
    for col in df.columns
  ]

  # Tạo cấu trúc bảng
  column_definitions = ", ".join(
    f"{col} TEXT" for col in columns
  )

  cursor.execute(f"""
      CREATE TABLE IF NOT EXISTS {table_name} (
          source_row_number INTEGER PRIMARY KEY,
          {column_definitions}
      )
  """)

  # Chuẩn bị câu lệnh INSERT
  column_names = ", ".join(columns)

  placeholders = ", ".join(["?"] * (len(columns) + 1))

  update_columns = ", ".join(
    f"{col} = excluded.{col}"
    for col in columns
  )

  sql = f"""
      INSERT INTO {table_name} (
          source_row_number, {column_names}
      )
      VALUES ({placeholders})
      ON CONFLICT(source_row_number)
      DO UPDATE SET {update_columns}
  """

  # Nạp dữ liệu từng dòng
  for row_number, (_, row) in enumerate(df.iterrows(), start=1):
    values = tuple(
        None if pd.isna(value) else value
        for value in row
    )

    cursor.execute(sql, (row_number, *values))

  # Kiểm tra số dòng sau khi nạp
  total_rows = cursor.execute(
      f"SELECT COUNT(*) FROM {table_name}"
  ).fetchone()[0]

  if total_rows != len(df):
    raise ValueError(
        f"{table_name}: expected {len(df)} rows, got {total_rows}"
    )

  return total_rows     
        
def main() -> None:
  print("---START---")

  products_raw = pd.read_csv(RAW_DATA_PATH / "products.csv")
  products = clean_product(products_raw)

  customers_raw = pd.read_csv(RAW_DATA_PATH / "customers.csv")
  customers = clean_customer(customers_raw)
  customer_ids = set(customers["customer_id"].dropna())
  
  orders_raw = pd.read_csv(RAW_DATA_PATH / "orders_raw.csv")
  orders = clean_order(orders_raw)
  
  order_merge = orders.merge(
        customers,
        on="customer_id",
        how="left",
        validate="many_to_one"
    ).merge(
        products,
        on="product_id",
        how="left",
        validate="many_to_one"
    )
  
  invalid_records = {}
  for order in order_merge.itertuples():
    errors = validate(order, customer_ids=customer_ids)

    # Lưu đơn hàng vi phạm ít nhất một điều kiện
    if errors:
        invalid_records[order.index] = " | ".join(errors)
    
  invalid_mask = order_merge.index.isin(invalid_records)    
  valid_orders = order_merge.loc[~invalid_mask].copy()
  
  paid = valid_orders.loc[
      (order_merge["status"] == "PAID")
    ].copy()
  paid["revenue"] = (paid["quantity"] * paid["unit_price"] * (1 - paid["discount_pct"])).round().astype("int64")
  top10_orders = (paid.sort_values(by=["revenue", "order_id"], ascending=[False, True]).head(10)[["order_id", "full_name", "product_name", "quantity", "revenue"]])

  print("\n---TOP 10 đơn hàng PAID lớn nhất---")
  print(top10_orders.to_string(index=False))
  
  category_ranking = (
    paid.groupby("category")
    .agg(
        total_quantity=("quantity", "sum"),
        total_orders=("order_id", "nunique"),
        total_revenue=("revenue", "sum"),
        total_products=("product_id", "nunique"),
    )
    .reset_index()
    .sort_values(
        by=["total_quantity", "total_revenue", "category"],
        ascending=[False, False, True],
        ignore_index=True,
    )
  )

  print("\n---Tổng hợp doanh thu theo danh mục---")
  print(category_ranking.to_string(index=False))

  revenues = paid["revenue"].tolist()
  window_size = 200
  print(f"\n---Peak Window ({window_size} đơn)---")
  try:
    max_revenue, start_index = peak_fixed_sliding_window(revenues, window_size)
    print(f"{max_revenue:,} VND (index={start_index})")
  except ValueError as error:
    print(error)
  
  target = 500000000
  try:
    min_orders = shortest_burst_dynamic_window(revenues, target)

    if min_orders is not None:
      print(f"\n---Đạt ({target} nhanh nhất): {min_orders} đơn---")
    else:
      print("Không đủ doanh thu để đạt 500M")
  except ValueError as error:
    print(error)
    
  pair_count = count_pairs_two_pointers(sorted(set(revenues)), 2000000)
  print(f"\n---Số cặp = 2M: {pair_count}---")
  
  print("\n\n---Đọc toàn bộ CSV bằng Pandas & Nạp vào SQLite---")
  load_all_csv_to_sqlite(RAW_DATA_PATH, DB_PATH)
  print("\n---END---")


if __name__ == "__main__":
  main()
