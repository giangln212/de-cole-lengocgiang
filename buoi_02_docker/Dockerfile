# ==============================================================================
# DOCKERFILE MẪU - BƯỚC 3: POSTGRESQL 16 KÈM BẢNG DỮ LIỆU KHỞI TẠO MẪU
# Khóa học Data Engineering (Buổi 02) - Học viên KHÔNG cần tự viết code!
# ==============================================================================

# 1. Lấy Image chính thức PostgreSQL 16 trên nền Alpine Linux siêu nhẹ
FROM postgres:16-alpine

# 2. Sao chép file init.sql vào thư mục khởi tạo đặc biệt của PostgreSQL.
#    Nguyên lý: Lần đầu tiên chạy khi Volume còn TRỐNG, PostgreSQL tự động
#    thực thi mọi file .sql nằm trong /docker-entrypoint-initdb.d/!
COPY init.sql /docker-entrypoint-initdb.d/01_init.sql

# 3. Khai báo cổng nội bộ mặc định của PostgreSQL
EXPOSE 5432
