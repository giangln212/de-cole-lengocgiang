-- ============================================================================
-- Tệp khởi tạo bảng mẫu cho Phòng Lab Buổi 02 (Database: company_db)
-- PostgreSQL chỉ tự động chạy file này LẦN ĐẦU khi Volume pg_data còn trống.
-- ============================================================================

CREATE TABLE IF NOT EXISTS nhan_vien (
    id SERIAL PRIMARY KEY,
    ho_ten VARCHAR(100) NOT NULL,
    phong_ban VARCHAR(50) NOT NULL,
    vai_tro VARCHAR(50) NOT NULL,
    ngay_tao TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO nhan_vien (ho_ten, phong_ban, vai_tro) VALUES
    ('Nguyễn Minh Anh', 'Data Team', 'Data Engineer'),
    ('Trần Quốc Bảo', 'Data Team', 'Data Analyst'),
    ('Lê Thu Hà', 'AI & Analytics', 'Data Scientist');
