from models.db import get_db_connection
import math


def get_product_by_id(product_id):
    """Lấy chi tiết 1 sản phẩm theo ID kèm theo Size và Ảnh phụ"""
    conn = get_db_connection()
    try:
        # KHÔNG CHO XEM CHI TIẾT NẾU ĐÃ BỊ ẨN
        query = """
            SELECT p.*, c.ten_loai, m.ten_nsx 
            FROM products p
            LEFT JOIN product_categories c ON p.loai_sp = c.id
            LEFT JOIN manufacturers m ON p.ma_nsx = m.id
            WHERE p.id = ? AND p.trang_thai = 'Đang bán'
        """
        product = conn.execute(query, (product_id,)).fetchone()
        
        if not product:
            return None
            
        prod_dict = dict(product)
        
        # Lấy danh sách Size và Tồn kho của size đó
        sizes = conn.execute("SELECT size, so_luong FROM product_stock WHERE product_id=?", (product_id,)).fetchall()
        prod_dict['size_list'] = [dict(s) for s in sizes]
        
        # Lấy danh sách Ảnh phụ
        imgs = conn.execute("SELECT hinh_anh FROM product_images WHERE product_id=?", (product_id,)).fetchall()
        prod_dict['images_list'] = [dict(i) for i in imgs]
        
        return prod_dict
    except Exception as e:
        print(f"Lỗi truy vấn chi tiết sản phẩm: {e}")
        return None
    finally:
        conn.close()


def get_featured_products(limit=4):
    """Lấy danh sách sản phẩm nổi bật cho trang chủ"""
    conn = get_db_connection()
    try:
        # CHỈ LẤY SẢN PHẨM ĐANG BÁN
        products = conn.execute('''
            SELECT * FROM products 
            WHERE trang_thai = 'Đang bán'
            ORDER BY id DESC 
            LIMIT ?
        ''', (limit,)).fetchall()
        return products
    except Exception as e:
        print(f"Lỗi truy vấn sản phẩm: {e}")
        return []
    finally:
        conn.close()
    
def get_categories_with_count():
    """Lấy danh sách danh mục và đếm số lượng sản phẩm trong mỗi danh mục"""
    conn = get_db_connection()
    # CHỈ ĐẾM CÁC SẢN PHẨM ĐANG BÁN VÀO TỔNG SỐ LƯỢNG CỦA DANH MỤC
    categories = conn.execute('''
        SELECT c.id, c.ten_loai, COUNT(p.id) as count 
        FROM product_categories c 
        LEFT JOIN products p ON c.id = p.loai_sp AND p.trang_thai = 'Đang bán'
        GROUP BY c.id
    ''').fetchall()
    conn.close()
    return categories

def get_brands():
    """Lấy danh sách thương hiệu (nhà sản xuất)"""
    conn = get_db_connection()
    brands = conn.execute("SELECT id, ten_nsx FROM manufacturers").fetchall()
    conn.close()
    return brands

def get_filtered_products(search, category_id, brand_id, color, sort_by, page, limit=10):
    """Lọc, sắp xếp và phân trang sản phẩm"""
    conn = get_db_connection()
    
    # CHỈ LẤY SẢN PHẨM ĐANG BÁN
    query = "SELECT * FROM products WHERE trang_thai = 'Đang bán'"
    params = []

    # Xử lý các điều kiện lọc
    if search:
        query += " AND ten_sp LIKE ?"
        params.append(f'%{search}%')
    if category_id:
        query += " AND loai_sp = ?"
        params.append(category_id)
    if brand_id:
        query += " AND ma_nsx = ?"
        params.append(brand_id)
    if color:
        query += " AND mau_sac = ?"
        params.append(color)

    # Đếm tổng số sản phẩm ĐÃ LỌC để tính tổng số trang
    count_query = query.replace("SELECT *", "SELECT COUNT(id)")
    total_products = conn.execute(count_query, params).fetchone()[0]
    total_pages = math.ceil(total_products / limit) if total_products > 0 else 1

    # Xử lý sắp xếp
    if sort_by == 'price_asc':
        query += " ORDER BY gia_ban ASC"
    elif sort_by == 'price_desc':
        query += " ORDER BY gia_ban DESC"
    elif sort_by == 'newest':
        query += " ORDER BY id DESC"
    else:
        query += " ORDER BY id ASC" # Mặc định

    # Xử lý phân trang
    offset = (page - 1) * limit
    query += " LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    products = conn.execute(query, params).fetchall()
    conn.close()
    
    return products, total_pages



def get_related_products(category_id, current_product_id, limit=4):
    """Lấy danh sách sản phẩm cùng danh mục để gợi ý"""
    conn = get_db_connection()
    try:
        # CHỈ GỢI Ý SP ĐANG BÁN
        query = """
            SELECT * FROM products 
            WHERE loai_sp = ? AND id != ? AND trang_thai = 'Đang bán'
            ORDER BY RANDOM() LIMIT ?
        """
        products = conn.execute(query, (category_id, current_product_id, limit)).fetchall()
        return products
    except Exception as e:
        print(f"Lỗi lấy sản phẩm liên quan: {e}")
        return []
    finally:
        conn.close()
        