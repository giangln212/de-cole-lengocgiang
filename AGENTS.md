# AGENTS.md

## Project Context
- **Repository:** `de-cole-lengocgiang` — workspace học tập và phát triển các bài thực hành / dự án Data Engineering.
- **Tài liệu & cấu trúc hiện có:**
  - `README.md`: mô tả tổng quan repository.
  - `architecture.md`: tài liệu kiến trúc tổng thể của repository (cần cập nhật đồng bộ khi bổ sung module/pipeline mới).
  - `.gitignore`: chuẩn hóa cho Python (`uv`, `poetry`, `pytest`, `ruff`, `mypy`, Jupyter) và bỏ qua file nhạy cảm/dữ liệu thô (`.env`, `data/raw/`, `*.parquet`, `*.tar`, `.history`).
  - `.agents/skills/`: lưu trữ chín skill Data Engineering được liệt kê trong phần Skill Routing.
- **Định hướng công nghệ:** Python, SQL, Data Modeling / Data Quality, Apache Airflow, dbt và hạ tầng dữ liệu.

## Skill Routing
Repo nạp chín skill Data Engineering từ `.agents/skills/<skill-name>/SKILL.md`. Trước khi thực hiện tác vụ trong bảng, agent **phải đọc file `SKILL.md` tương ứng**.

| Tác vụ / Miền công việc | Skill sử dụng | Đường dẫn |
| :--- | :--- | :--- |
| Viết, review hoặc test code Python / Notebook | `python-dev` | `.agents/skills/python-dev/SKILL.md` |
| Phân tích `EXPLAIN` và tối ưu truy vấn SQL | `optimizing-sql-queries` | `.agents/skills/optimizing-sql-queries/SKILL.md` |
| Nạp dữ liệu batch hoặc incremental từ file, API và database | `building-ingestion-pipelines` | `.agents/skills/building-ingestion-pipelines/SKILL.md` |
| Khử trùng lặp, upsert và đảm bảo kết quả ổn định khi chạy lại | `writing-idempotent-transformations` | `.agents/skills/writing-idempotent-transformations/SKILL.md` |
| Kiểm tra freshness, khóa trùng, giá trị NULL và toàn vẹn tham chiếu | `implementing-data-quality-checks` | `.agents/skills/implementing-data-quality-checks/SKILL.md` |
| Điều tra pipeline lỗi hoặc dữ liệu thiếu, trùng, sai lệch | `debugging-data-pipelines` | `.agents/skills/debugging-data-pipelines/SKILL.md` |
| Xác định grain và thiết kế bảng fact, dimension | `modeling-dimensional-data` | `.agents/skills/modeling-dimensional-data/SKILL.md` |
| Xây dựng, kiểm thử và xử lý lỗi model dbt | `using-dbt-for-analytics-engineering` | `.agents/skills/using-dbt-for-analytics-engineering/SKILL.md` |
| Thiết kế và viết Airflow DAG, cấu hình lịch chạy và retry | `authoring-airflow-dags` | `.agents/skills/authoring-airflow-dags/SKILL.md` |

## General Rules
- **Bảo mật & dữ liệu:** Tuyệt đối không commit file `.env`, thông tin xác thực, API key, `data/raw/` hoặc các file dữ liệu lớn (`*.parquet`, `*.tar`) lên Git. Không hardcode secret trong code hay cấu hình.
- **Bảo toàn nguồn skill:** Không tự ý chỉnh sửa hoặc xóa các thư mục repo gốc bên trong `.agents/skills/` khi thực hiện các bài tập/dự án, trừ khi được yêu cầu trực tiếp.
- **Chất lượng & tính an toàn của pipeline:**
  - Code ETL/ELT, SQL và DAG phải đảm bảo tính **idempotent** (chạy lại không gây trùng lặp hoặc sai lệch dữ liệu).
  - Mọi thay đổi schema, backfill hoặc thao tác xóa dữ liệu phải có cảnh báo và xác nhận rõ ràng.
  - Giữ nguyên các comment/docstring hiện có không liên quan đến phạm vi chỉnh sửa.
- **Trung thực kỹ thuật:** Chỉ báo cáo tên file, ký hiệu, cấu hình và kết quả test/lệnh đã trực tiếp đọc hoặc chạy kiểm chứng.

## Additional Instructions
- **Ngôn ngữ giao tiếp:** Trả lời bằng tiếng Việt ngắn gọn, rõ ràng; giữ nguyên tên kỹ thuật, lệnh CLI, tên bảng/cột và đường dẫn file bằng tiếng Anh trong code span.
- **Tổ chức mã nguồn:** Chia cấu trúc thư mục rõ ràng theo từng module/buổi học mới; luôn kèm hướng dẫn chạy nhanh (lệnh khởi chạy, biến môi trường mẫu) trong `README.md` hoặc comment đầu file khi tạo thành phần mới.
- **Đồng bộ tài liệu:** Khi bổ sung kiến trúc, pipeline hoặc thành phần hạ tầng mới, đề xuất cập nhật `architecture.md` tương ứng.

## Definition of Done
Một tác vụ chỉ được coi là hoàn thành (**Done**) khi đạt đủ các tiêu chí sau:
1. **Đúng phạm vi:** Code và cấu hình được đặt đúng vị trí yêu cầu, không phát sinh file rác hoặc chỉnh sửa ngoài phạm vi.
2. **Đã kiểm chứng:** Đã chạy kiểm tra thực tế phù hợp với loại thay đổi (ví dụ: cú pháp/lint Python bằng `ruff` hoặc `pytest`, parse DAG Airflow, `dbt parse`/`dbt build`, hoặc validate cấu hình) và nêu rõ phạm vi đã test.
3. **Tuân thủ `.gitignore` & bảo mật:** Không để lộ credential và không tạo dữ liệu raw nằm ngoài quy tắc ignore.
4. **Báo cáo rõ ràng:** Liệt kê ngắn gọn các file đã tạo/sửa, kết quả kiểm tra thực tế và các bước người dùng cần chạy tiếp (nếu có).
