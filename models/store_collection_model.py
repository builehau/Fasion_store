import sqlite3
import os
import math

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_shop_data(category_id=None, brand_id=None, sort_by='newest', page=1, limit=12):
    conn = get_db_connection()
    try:
        offset = (page - 1) * limit
        params = []
        
        # 1. LẤY SẢN PHẨM ĐANG BÁN
        query = "SELECT p.*, c.ten_loai, b.ten_nsx FROM products p LEFT JOIN product_categories c ON p.loai_sp = c.id LEFT JOIN manufacturers b ON p.ma_nsx = b.id WHERE p.trang_thai = 'Đang bán'"
        count_query = "SELECT COUNT(*) FROM products p WHERE p.trang_thai = 'Đang bán'"
        
        # Bộ lọc
        if category_id:
            query += " AND p.loai_sp = ?"
            count_query += " AND p.loai_sp = ?"
            params.append(category_id)
            
        if brand_id:
            query += " AND p.ma_nsx = ?"
            count_query += " AND p.ma_nsx = ?"
            params.append(brand_id)

        # Sắp xếp
        if sort_by == 'price_asc':
            query += " ORDER BY p.gia_ban ASC"
        elif sort_by == 'price_desc':
            query += " ORDER BY p.gia_ban DESC"
        else: # newest
            query += " ORDER BY p.id DESC"
            
        # Phân trang
        query += " LIMIT ? OFFSET ?"
        params_with_limit = params + [limit, offset]
        
        products = [dict(row) for row in conn.execute(query, params_with_limit).fetchall()]
        
        total_records = conn.execute(count_query, params).fetchone()[0]
        total_pages = math.ceil(total_records / limit) if total_records > 0 else 1

        # 2. LẤY DANH MỤC VÀ THƯƠNG HIỆU ĐỂ HIỂN THỊ LÊN BỘ LỌC
        categories = [dict(row) for row in conn.execute("SELECT * FROM product_categories").fetchall()]
        brands = [dict(row) for row in conn.execute("SELECT * FROM manufacturers").fetchall()]

        return products, categories, brands, total_pages
    finally:
        conn.close()