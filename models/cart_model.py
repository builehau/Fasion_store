import sqlite3
import os

def get_db_connection():
    base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    db_path = os.path.join(base_dir, 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_or_create_cart(ma_kh):
    """Lấy ID giỏ hàng 'Đang xử lý', nếu chưa có thì tạo mới."""
    conn = get_db_connection()
    try:
        cart = conn.execute("SELECT id FROM carts WHERE ma_kh = ? AND trang_thai = 'Đang xử lý'", (ma_kh,)).fetchone()
        if cart:
            return cart['id']
        
        # Tạo giỏ mới nếu khách hàng chưa có giỏ
        cursor = conn.execute("INSERT INTO carts (ma_kh, tong_tien, trang_thai) VALUES (?, 0, 'Đang xử lý')", (ma_kh,))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()

def update_cart_total(cart_id):
    """Tính lại tổng tiền của giỏ hàng và cập nhật vào bảng carts"""
    conn = get_db_connection()
    try:
        total_row = conn.execute("SELECT SUM(so_luong * gia_ban) as total FROM cart_details WHERE ma_gh = ?", (cart_id,)).fetchone()
        tong_tien = total_row['total'] if total_row['total'] else 0
        conn.execute("UPDATE carts SET tong_tien = ? WHERE id = ?", (tong_tien, cart_id))
        conn.commit()
    finally:
        conn.close()

def add_to_cart(ma_kh, ma_sp, so_luong, size):
    """Thêm sản phẩm vào giỏ hoặc cộng dồn nếu đã tồn tại cùng size"""
    cart_id = get_or_create_cart(ma_kh)
    conn = get_db_connection()
    try:
        # Lấy giá bán gốc từ bảng products
        product = conn.execute("SELECT gia_ban FROM products WHERE id = ?", (ma_sp,)).fetchone()
        if not product: return False
        gia_ban = product['gia_ban']

        # Kiểm tra sản phẩm đã có trong giỏ với size này chưa
        item = conn.execute("SELECT id, so_luong FROM cart_details WHERE ma_gh = ? AND ma_sp = ? AND size = ?", 
                            (cart_id, ma_sp, size)).fetchone()
        
        if item:
            # Cộng dồn số lượng
            conn.execute("UPDATE cart_details SET so_luong = so_luong + ? WHERE id = ?", (so_luong, item['id']))
        else:
            # Thêm mới vào giỏ
            conn.execute("INSERT INTO cart_details (ma_gh, ma_sp, so_luong, gia_ban, size) VALUES (?, ?, ?, ?, ?)",
                         (cart_id, ma_sp, so_luong, gia_ban, size))
        conn.commit()
    finally:
        conn.close()
    
    update_cart_total(cart_id) # Cập nhật lại tổng tiền giỏ hàng
    return True

def get_cart_items(ma_kh):
    """Lấy toàn bộ sản phẩm trong giỏ để hiển thị ra trang Cart"""
    cart_id = get_or_create_cart(ma_kh)
    conn = get_db_connection()
    try:
        # === ĐÃ BỔ SUNG LẤY TRẠNG THÁI VÀ TỒN KHO TỪ BẢNG PRODUCTS ===
        query = """
            SELECT cd.id as detail_id, cd.so_luong, cd.gia_ban, cd.size, 
                   p.id as product_id, p.ten_sp, p.hinh_anh, p.mau_sac,
                   p.trang_thai, p.so_luong AS ton_kho
            FROM cart_details cd
            JOIN products p ON cd.ma_sp = p.id
            WHERE cd.ma_gh = ?
        """
        items = conn.execute(query, (cart_id,)).fetchall()
        cart = conn.execute("SELECT tong_tien FROM carts WHERE id = ?", (cart_id,)).fetchone()
        
        return [dict(row) for row in items], (cart['tong_tien'] if cart else 0)
    finally:
        conn.close()

def update_item_qty(detail_id, new_qty):
    """Cập nhật số lượng của 1 sản phẩm"""
    conn = get_db_connection()
    try:
        cart_row = conn.execute("SELECT ma_gh FROM cart_details WHERE id = ?", (detail_id,)).fetchone()
        if cart_row:
            conn.execute("UPDATE cart_details SET so_luong = ? WHERE id = ?", (new_qty, detail_id))
            conn.commit()
            update_cart_total(cart_row['ma_gh'])
    finally:
        conn.close()

def remove_item(detail_id):
    """Xóa 1 sản phẩm khỏi giỏ"""
    conn = get_db_connection()
    try:
        cart_row = conn.execute("SELECT ma_gh FROM cart_details WHERE id = ?", (detail_id,)).fetchone()
        if cart_row:
            conn.execute("DELETE FROM cart_details WHERE id = ?", (detail_id,))
            conn.commit()
            update_cart_total(cart_row['ma_gh'])
    finally:
        conn.close()