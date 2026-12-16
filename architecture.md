# Kiến trúc repository `de-cole-lengocgiang`

Repository gồm ba bài thực hành. Buổi 02 dựng PostgreSQL cục bộ với Docker Compose. Buổi 03 so sánh cách triển khai ETL và SQL giữa phiên baseline và phiên dùng skill. Buổi 04 tập trung vào xử lý batch bằng Python và báo cáo doanh thu. Hai bài xử lý batch đọc trực tiếp từ `raw_data/`. Các script SQL của Buổi 03 chạy trên SQLite.

## Cấu trúc thư mục

```text
de-cole-lengocgiang/
├── AGENTS.md              # Quy ước làm việc và Skill Routing
├── .agents/skills/        # Chín skill Data Engineering của repo
├── raw_data/              # Dữ liệu đầu vào cục bộ, được Git bỏ qua
├── buoi_02_docker/        # PostgreSQL 16, Adminer và dữ liệu mẫu
├── buoi_03_git_ai/
│   ├── baseline/          # ETL Python và SQL SQLite của phiên baseline
│   └── with_skill/        # ETL Python và SQL SQLite của phiên dùng skill
└── buoi_04_python/        # ETL Python, báo cáo doanh thu và giải trình kỹ thuật
```

## Buổi 02 · PostgreSQL cục bộ

[Docker Compose](buoi_02_docker/docker-compose.yml) chạy `de-postgres` và `de-adminer` trên mạng `de-net`. PostgreSQL mở cổng `5432` trên máy host, còn Adminer truy cập được tại `http://localhost:8081` và kết nối đến PostgreSQL qua tên dịch vụ `de-postgres`.

[Dockerfile](buoi_02_docker/Dockerfile) xây image từ `postgres:16-alpine` và chép [init.sql](buoi_02_docker/init.sql) vào thư mục khởi tạo của PostgreSQL. Khi volume `pg_data` còn trống, PostgreSQL chạy script để tạo bảng `nhan_vien` và nạp dữ liệu mẫu trong database `company_db`. Volume lưu dữ liệu giữa các lần khởi động.

Từ thư mục gốc của repo, chạy `docker compose -f buoi_02_docker/docker-compose.yml up -d`.

## Buổi 03 · So sánh baseline và phiên dùng skill

| Thành phần | Baseline | Phiên dùng skill |
| --- | --- | --- |
| ETL và đối soát thanh toán | [etl_baseline.py](buoi_03_git_ai/baseline/etl_baseline.py) | [etl_with_skill.py](buoi_03_git_ai/with_skill/etl_with_skill.py) |
| Doanh thu theo ngày và danh mục | [revenue_baseline.sql](buoi_03_git_ai/baseline/revenue_baseline.sql) | [revenue_with_skill.sql](buoi_03_git_ai/with_skill/revenue_with_skill.sql) |

Các script Python đọc đơn hàng, khách hàng, sản phẩm, blacklist và sự kiện thanh toán. Mỗi phiên ghi báo cáo vào thư mục đầu ra riêng. Hai script SQLite chỉ dùng `orders_raw.csv` và `products.csv`, giữ phiên bản mới nhất theo `order_id` rồi tổng hợp đơn `PAID` vào `fct_daily_category_net_revenue`. Mỗi dòng của bảng đại diện cho một cặp `(order_date, category)`.

Các tiêu chí và kết quả so sánh của bài thực hành nằm trong [comparison_report.md](buoi_03_git_ai/comparison_report.md).

## Buổi 04 · ETL và báo cáo bằng Python

[ai_generated_etl.py](buoi_04_python/ai_generated_etl.py) dùng thư viện chuẩn Python để xử lý năm tệp trong `raw_data/`. Luồng xử lý gồm bốn bước.

1. Đọc `orders_raw.csv`, tra cứu khách hàng và sản phẩm từ `customers.csv` và `products.csv`, rồi áp dụng `blacklist_customers.txt`. Với mỗi `order_id`, giữ bản ghi có `order_timestamp` mới nhất. Nếu hai timestamp bằng nhau, giữ dòng xuất hiện sau.
2. Kiểm tra khóa tham chiếu, số lượng, giá và tỷ lệ giảm giá. Tính doanh thu thuần theo đơn và làm tròn đến VND.
3. Đọc `payment_events.jsonl` theo dòng, khử retry theo `event_id`, chuẩn hóa thời điểm về UTC+7 và tổng hợp giao dịch `SUCCESS` theo `order_id`. Đối soát gắn nhãn `Missing Payment`, `Double Charge` hoặc `Amount Mismatch`. Một đơn có thể có nhiều nhãn.
4. Ghi `quarantined_orders.csv`, `corrupted_payment_events.csv`, `anomalous_orders.csv` và `summary_report.json`. Script ghi vào thư mục tạm rồi thay thế từng tệp đầu ra sau khi xử lý xong đầu vào.

[ai_report.py](buoi_04_python/ai_report.py) dùng lại các hàm ETL để ghi báo cáo văn bản gồm số đơn `PAID` hợp lệ, tổng doanh thu thuần, top 5 thành phố, thống kê bất thường và thời gian chạy. [ai_tech_report.md](buoi_04_python/ai_tech_report.md) giải thích các cấu trúc dữ liệu và điểm nghẽn bộ nhớ. Script đọc file theo dòng, còn các bảng tra cứu và trạng thái khử trùng lặp vẫn chiếm RAM theo số khóa được giữ.

## Chạy các bài xử lý batch

Chuẩn bị dữ liệu trong `raw_data/` và chạy từ thư mục gốc của repo. Các script dùng thư viện chuẩn Python 3. CLI `sqlite3` cần hỗ trợ `.import --csv --schema` để chạy phiên dùng skill. Các ví dụ ghi đầu ra Python vào một thư mục tạm và chạy SQLite trên database trong bộ nhớ.

```bash
report_dir=$(mktemp -d)
python3 buoi_03_git_ai/baseline/etl_baseline.py --data-dir raw_data --output-dir "$report_dir/baseline"
python3 buoi_03_git_ai/with_skill/etl_with_skill.py --data-dir raw_data --output-dir "$report_dir/with_skill"
python3 buoi_04_python/ai_generated_etl.py --data-dir raw_data --output-dir "$report_dir/buoi_04"
python3 buoi_04_python/ai_report.py --data-dir raw_data --report "$report_dir/ai_report.txt"

sqlite3 :memory: < buoi_03_git_ai/baseline/revenue_baseline.sql
sqlite3 :memory: < buoi_03_git_ai/with_skill/revenue_with_skill.sql
```
