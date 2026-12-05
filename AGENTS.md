# AGENTS.md

## Project Context
- **Repository:** `de-cole-lengocgiang` — workspace học tập và phát triển các bài thực hành / dự án Data Engineering.
- **Tài liệu & cấu trúc hiện có:**
  - `README.md`: mô tả tổng quan repository.
  - `architecture.md`: tài liệu kiến trúc tổng thể của repository (cần cập nhật đồng bộ khi bổ sung module/pipeline mới).
  - `.gitignore`: chuẩn hóa cho Python (`uv`, `poetry`, `pytest`, `ruff`, `mypy`, Jupyter) và bỏ qua file nhạy cảm/dữ liệu thô (`.env`, `data/raw/`, `*.parquet`, `*.tar`, `.history`).
  - `.agents/skills/`: lưu trữ các bộ skill chuyên biệt cho Data Engineering (`agents`, `awesome-data-engineering-skills`, `dbt-agent-skills`, `ai-dev-kit`).
- **Định hướng công nghệ:** Python, SQL, Data Modeling / Data Quality, Apache Airflow, dbt và hạ tầng dữ liệu.

## Skill Routing
Các skill đã được đặt ở cấp 1 tại `.agents/skills/<skill-name>/SKILL.md` để Antigravity tự động khám phá. Trước khi thực hiện tác vụ thuộc các nhóm dưới đây, agent **phải đọc file `SKILL.md` tương ứng** để tuân thủ quy trình và best practices:

| Tác vụ / Miền công việc | Skill sử dụng | Đường dẫn |
| :--- | :--- | :--- |
| Viết, review hoặc test code Python / Notebook | `python-dev` | `.agents/skills/python-dev/SKILL.md` |
| Tối ưu & viết truy vấn SQL | `optimizing-sql-queries` | `.agents/skills/optimizing-sql-queries/SKILL.md` |
| Xây dựng pipeline ingestion & biến đổi idempotent | `building-ingestion-pipelines`, `writing-idempotent-transformations` | `.agents/skills/<skill>/SKILL.md` |
| Thiết kế kiến trúc Medallion & Dimensional Modeling | `designing-medallion-architecture`, `modeling-dimensional-data` | `.agents/skills/<skill>/SKILL.md` |
| Kiểm soát chất lượng dữ liệu & Data Contracts | `implementing-data-quality-checks`, `designing-data-contracts` | `.agents/skills/<skill>/SKILL.md` |
| Thiết kế, viết, test và debug Airflow DAG | `authoring-dags`, `testing-dags`, `debugging-dags`, `airflow` | `.agents/skills/<skill>/SKILL.md` |
| Tích hợp dbt với Airflow (Cosmos) | `cosmos-dbt-core` | `.agents/skills/cosmos-dbt-core/SKILL.md` |
| Xây dựng, kiểm thử và tài liệu hóa dbt models | `building-dbt-models`, `testing-dbt-projects`, `documenting-dbt-models` | `.agents/skills/<skill>/SKILL.md` |
| Vận hành dbt CLI, unit test & xử lý lỗi dbt | `using-dbt-for-analytics-engineering`, `running-dbt-commands`, `adding-dbt-unit-test`, `troubleshooting-dbt-job-errors` | `.agents/skills/<skill>/SKILL.md` |
| Review code & CI/CD cho data pipeline | `reviewing-data-pipeline-code`, `implementing-data-cicd` | `.agents/skills/<skill>/SKILL.md` |

> **Quy tắc chọn skill khi trùng chủ đề:**
> - Với Airflow: ưu tiên `airflow`, `authoring-dags`, `testing-dags`, `debugging-dags` (nhóm Astronomer) cho quy trình CLI/thực thi DAG, kết hợp `authoring-airflow-dags`, `debugging-airflow-pipelines` cho pattern thiết kế tổng quát.
> - Với dbt: dùng `using-dbt-for-analytics-engineering`, `running-dbt-commands`, `adding-dbt-unit-test`, `troubleshooting-dbt-job-errors` (nhóm dbt Labs) cho chuẩn vận hành CLI/unit test, và `building-dbt-models`, `testing-dbt-projects`, `documenting-dbt-models` cho thiết kế layer/model.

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
