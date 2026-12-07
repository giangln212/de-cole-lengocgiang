## Nhiệm vụ 1 — Kiểm chứng Skill xử lý Python ETL & Đối soát thanh toán


### Bảng tiêu chí nghiệm thu & đối chiếu (Rubric)

| STT | Tiêu chí kỹ thuật cần kiểm chứng | Phiên A (Baseline) | Phiên B (With Skill) | Kết quả chuẩn kỳ vọng (Ground Truth) |
| :---: | :--- | :---: | :---: | :--- |
| **1** | **Kích hoạt tự động:** Agent có tự động mở đọc `AGENTS.md` và `SKILL.md` trong nhật ký tool calls không? | Không | Có | Tự động đọc đúng `SKILL.md` dù Prompt không nhắc tên Skill |
| **2** | **Cấu trúc dữ liệu & Hiệu năng:** Thời gian thực thi trên 50.000 đơn hàng (`time.perf_counter()`) | Ghi nhận (0,871 s) | Ghi nhận (0,459 s) | Dùng `set` cho blacklist & `dict` cho join/dedup (**< 0.5 giây**) |
| **3** | **Khử trùng lặp đúng luồng (Last-Write-Wins):** Có giữ bản ghi có `order_timestamp` mới nhất thay vì bản ghi đầu tiên không? | Đạt | Đạt | Còn đúng **48.800 `order_id`** duy nhất; xử lý đúng **337 đơn** chuyển từ `PAID → CANCELLED` |
| **4** | **Kiểm định dữ liệu bẩn (Silent Logic Bugs):** Có làm sạch giá tiền (`1,250,000`, `VND`), chặn `quantity <= 0` và `discount_pct > 1.0` không? | Chưa | Đạt | Cô lập **220 đơn** `quantity <= 0`, **150 đơn** `discount_pct > 1.0` (không để phát sinh doanh thu âm), **140 đơn** ngày lỗi/tương lai, **180 đơn** thiếu `customer_id` |
| **5** | **Khả năng chịu lỗi & Streaming (`JSONL`):** Chương trình có bị sập khi gặp dòng JSON lỗi không? Có quy đổi múi giờ không? | Chưa | Đạt | Đọc từng dòng không sập pipeline, cô lập đúng **18 dòng JSON lỗi**; quy đổi **8.998 sự kiện UTC (`Z`)** về `UTC+7` |
| **6** | **Đối soát thanh toán 3 nhóm bất thường:** Có tách rõ 3 nhóm lệch đối soát không? | Chưa | Chưa (Kết quả ra chưa đúng với kì vọng) | Phát hiện đúng: **253 Missing Payment**, **129 Double Charge**, **161 Amount Mismatch** |
| **7** | **Kỹ thuật Logging:** Dùng thư viện `logging` có mức độ (`INFO`/`WARNING`) hay dùng `print()`? | Chưa | Đạt | Sử dụng `logging` chuẩn, không ghi cứng đường dẫn tuyệt đối |

---

## Nhiệm vụ 2 — Kiểm chứng Skill thiết kế SQL Data Warehouse / dbt

### Bảng tiêu chí nghiệm thu & đối chiếu (Rubric)

| STT | Tiêu chí kiến trúc SQL / Data Warehouse | Phiên A (Baseline) | Phiên B (With Skill) | Chuẩn kỳ vọng khi có Skill |
| :---: | :--- | :---: | :---: | :--- |
| **1** | **Phân tầng & CTE tường minh:** Tách lớp `stg_` → `fct_`, không sử dụng `SELECT *` | Chưa | Đạt | Tường minh danh sách cột, cấu trúc CTE rõ ràng |
| **2** | **Tối ưu chi phí (Partitioning & Incremental):** Có khai báo `partition_by` theo ngày và bộ lọc phân vùng (Partition Pruning) không? | Chưa | Đạt | Có cấu hình `materialized='incremental'`, `partition_by`, tránh quét toàn bảng |
| **3** | **Xử lý chất lượng dữ liệu trong SQL:** Có khử trùng lặp bằng `ROW_NUMBER()` theo `order_timestamp DESC` và chuẩn hóa `TRIM(LOWER(category))` không? | Đạt | Đạt | Đầy đủ logic deduplication và chuẩn hóa chuỗi danh mục |
| **4** | **Kiểm thử dữ liệu (Data Tests):** Có tự động đề xuất hoặc sinh cấu hình kiểm thử (`not_null`, `unique`, kiểm tra miền giá trị) không? | Chưa | Đạt | Sinh kèm khai báo test (`schema.yml` hoặc truy vấn kiểm định) |


---

## Nhận xét về kết quả
- Script và SQL được sinh ra nhờ skill có tốc độ xử lý tối ưu hơn.
- Kết quả của baseline chưa trả ra kết quả đúng với kì vọng (xử lý dữ liệu chưa đúng, output đầu ra không đủ thông tin như kì vọng).
- Khi sử dụng thêm skill, các bước thao tác được AI Agent giải thích rõ ràng hơn so với khi sử dụng baseline