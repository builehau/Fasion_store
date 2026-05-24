import sqlite3
import os

def init_database():
    # Tìm đường dẫn tuyệt đối đến file store.db
    base_dir = os.path.abspath(os.path.dirname(__file__))
    db_path = os.path.join(base_dir, 'database', 'store.db')
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 1. Tạo bảng products nếu chưa có
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ten_sp TEXT NOT NULL,
            gia REAL NOT NULL,
            hinh_anh TEXT
        )
    ''')

    # 2. Xóa dữ liệu cũ (nếu có) để test cho sạch
    cursor.execute('DELETE FROM products')

    # 3. Thêm dữ liệu mẫu (Mock data)
    sample_products = [
        ('Áo Vest Nam Đen Classic', 1500000, 'https://images.unsplash.com/photo-1598808503746-f34c53b9323e?q=80&w=400&auto=format&fit=crop'),
        ('Áo Sơ Mi Trắng Premium', 650000, 'https://images.unsplash.com/photo-1603252109303-2751441dd157?q=80&w=400&auto=format&fit=crop'),
        ('Quần Âu Xám Ghi', 850000, 'https://images.unsplash.com/photo-1624378439575-d8705ad7ae80?q=80&w=400&auto=format&fit=crop'),
        ('Cà vạt Lụa Tơ Tằm', 250000, 'https://images.unsplash.com/photo-1614252235316-8a45716111ed?q=80&w=400&auto=format&fit=crop')
    ]

    cursor.executemany('''
        INSERT INTO products (ten_sp, gia, hinh_anh)
        VALUES (?, ?, ?)
    ''', sample_products)

    # Lưu thay đổi và đóng kết nối
    conn.commit()
    conn.close()
    print("Đã khởi tạo bảng products và thêm dữ liệu mẫu thành công!")

if __name__ == '__main__':
    init_database()