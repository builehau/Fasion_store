import sqlite3
import os
import math
from utils.smart_helpers import generate_barcode
from utils.smart_helpers import generate_barcode, log_action
def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_all_products(search='', category_id=None, brand_id=None, status=None, page=1, limit=10):
    conn = get_db_connection()
    try:
        count_query = "SELECT COUNT(*) FROM products p WHERE (p.ten_sp LIKE ? OR p.ma_sp LIKE ?)"
        params_count = [f'%{search}%', f'%{search}%']
        
        if category_id:
            count_query += " AND p.loai_sp = ?"
            params_count.append(category_id)
        if brand_id:
            count_query += " AND p.ma_nsx = ?"
            params_count.append(brand_id)
        if status:
            count_query += " AND p.trang_thai = ?"
            params_count.append(status)
            
        total_records = conn.execute(count_query, params_count).fetchone()[0]
        total_pages = math.ceil(total_records / limit) if total_records > 0 else 1

        query = """
            SELECT p.*, c.ten_loai, m.ten_nsx 
            FROM products p
            LEFT JOIN product_categories c ON p.loai_sp = c.id
            LEFT JOIN manufacturers m ON p.ma_nsx = m.id
            WHERE (p.ten_sp LIKE ? OR p.ma_sp LIKE ?)
        """
        params = [f'%{search}%', f'%{search}%']
        
        if category_id:
            query += " AND p.loai_sp = ?"
            params.append(category_id)
        if brand_id:
            query += " AND p.ma_nsx = ?"
            params.append(brand_id)
        if status:
            query += " AND p.trang_thai = ?"
            params.append(status)
            
        offset = (page - 1) * limit
        query += " ORDER BY p.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        products = [dict(row) for row in conn.execute(query, params).fetchall()]
        
        for p in products:
            sizes = conn.execute("SELECT size, so_luong FROM product_stock WHERE product_id=?", (p['id'],)).fetchall()
            p['size_list'] = [dict(s) for s in sizes]
            p['so_luong'] = sum([s['so_luong'] for s in p['size_list']])
            
            imgs = conn.execute("SELECT hinh_anh FROM product_images WHERE product_id=?", (p['id'],)).fetchall()
            p['images_list'] = [dict(i) for i in imgs]

        return products, total_pages
    finally:
        conn.close()

def get_stock_alerts():
    conn = get_db_connection()
    try:
        low_query = "SELECT p.ma_sp, p.ten_sp, p.hinh_anh, p.so_luong, c.ten_loai FROM products p LEFT JOIN product_categories c ON p.loai_sp = c.id WHERE p.so_luong < 10 AND p.trang_thai = 'Đang bán'"
        low_stock = [dict(row) for row in conn.execute(low_query).fetchall()]

        high_query = "SELECT p.ma_sp, p.ten_sp, p.hinh_anh, p.so_luong, c.ten_loai FROM products p LEFT JOIN product_categories c ON p.loai_sp = c.id WHERE p.so_luong > 100 AND p.trang_thai = 'Đang bán'"
        high_stock = [dict(row) for row in conn.execute(high_query).fetchall()]
        return low_stock, high_stock
    finally:
        conn.close()

def get_categories_and_brands():
    conn = get_db_connection()
    cates = [dict(r) for r in conn.execute("SELECT * FROM product_categories").fetchall()]
    brands = [dict(r) for r in conn.execute("SELECT * FROM manufacturers").fetchall()]
    conn.close()
    return cates, brands

def toggle_product_status(product_id):
    conn = get_db_connection()
    try:
        sp = conn.execute("SELECT trang_thai FROM products WHERE id = ?", (product_id,)).fetchone()
        new_status = 'Ngừng kinh doanh' if sp['trang_thai'] == 'Đang bán' else 'Đang bán'
        conn.execute("UPDATE products SET trang_thai = ? WHERE id = ?", (new_status, product_id))
        log_action(conn, None, "Đổi trạng thái Sản phẩm", f"ID SP: {product_id} -> {new_status}")
        
        conn.commit()
        return True, "Cập nhật thành công"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()

# TÍNH NĂNG MỚI: XÓA SẢN PHẨM AN TOÀN
def delete_product(product_id):
    conn = get_db_connection()
    try:
        # Kiểm tra xem sản phẩm đã có trong hóa đơn nào chưa
        check_invoice = conn.execute("SELECT id FROM invoice_details WHERE ma_sp = ?", (product_id,)).fetchone()
        if check_invoice:
            return False, "Thất bại: Sản phẩm này đã phát sinh giao dịch (có trong hóa đơn). Bạn chỉ có thể chuyển sang trạng thái 'Ngừng kinh doanh' để không làm sai lệch báo cáo doanh thu."
            
        # Nếu chưa bán được cái nào, cho phép xóa cứng
        conn.execute("DELETE FROM product_stock WHERE product_id = ?", (product_id,))
        conn.execute("DELETE FROM product_images WHERE product_id = ?", (product_id,))
        conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
        conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
        
        # GHI NHẬT KÝ: XÓA CỨNG SP
        log_action(conn, None, "Xóa Cứng Sản phẩm", f"Đã xóa hoàn toàn ID SP: {product_id}")
        
        conn.commit()
        return True, "Xóa sản phẩm thành công!"
    except Exception as e:
        return False, f"Lỗi hệ thống: {str(e)}"
    finally:
        conn.close()

def save_product(data, product_id=None):
    conn = get_db_connection()
    try:
        total_qty = sum([int(s['qty']) for s in data.get('sizes', [])])

        if not data.get('ma_vach') or data['ma_vach'].strip() == "":
            data['ma_vach'] = data['ma_sp']
            
        # --- BỔ SUNG: KIỂM TRA TRÙNG LẶP MÃ SP, TÊN SP, MÃ VẠCH ---
        if product_id and str(product_id).strip() != "":
            dup = conn.execute("SELECT ma_sp, ten_sp, ma_vach FROM products WHERE (ma_sp=? OR ten_sp=? OR ma_vach=?) AND id!=?", 
                               (data['ma_sp'], data['ten_sp'], data['ma_vach'], product_id)).fetchone()
        else:
            dup = conn.execute("SELECT ma_sp, ten_sp, ma_vach FROM products WHERE ma_sp=? OR ten_sp=? OR ma_vach=?", 
                               (data['ma_sp'], data['ten_sp'], data['ma_vach'])).fetchone()
        
        if dup:
            dup = dict(dup)
            if dup['ma_sp'] == data['ma_sp']: return False, f"Lỗi: Mã sản phẩm '{data['ma_sp']}' đã tồn tại!"
            if dup['ten_sp'] == data['ten_sp']: return False, f"Lỗi: Tên sản phẩm '{data['ten_sp']}' đã có trong hệ thống!"
            if dup['ma_vach'] == data['ma_vach']: return False, f"Lỗi: Mã vạch (Barcode) '{data['ma_vach']}' đã bị trùng!"
        # -----------------------------------------------------------

        generate_barcode(data['ma_vach'])

        if product_id and str(product_id).strip() != "":
            conn.execute("""
                UPDATE products SET ma_sp=?, ten_sp=?, hinh_anh=?, loai_sp=?, mau_sac=?, 
                gia_ban=?, so_luong=?, ma_nsx=?, ma_vach=?, mo_ta=? WHERE id=?
            """, (data['ma_sp'], data['ten_sp'], data['hinh_anh'], data['loai_sp'], data['mau_sac'], 
                  data['gia_ban'], total_qty, data['ma_nsx'], data['ma_vach'], data.get('mo_ta', ''), product_id))
            real_id = product_id
        else:
            cur = conn.execute("""
                INSERT INTO products (ma_sp, ten_sp, hinh_anh, loai_sp, mau_sac, gia_ban, so_luong, ma_nsx, ma_vach, mo_ta, trang_thai)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Đang bán')
            """, (data['ma_sp'], data['ten_sp'], data['hinh_anh'], data['loai_sp'], data['mau_sac'], 
                  data['gia_ban'], total_qty, data['ma_nsx'], data['ma_vach'], data.get('mo_ta', '')))
            real_id = cur.lastrowid

        conn.execute("DELETE FROM product_stock WHERE product_id = ?", (real_id,))
        for s in data.get('sizes', []):
            conn.execute("INSERT INTO product_stock (product_id, size, so_luong) VALUES (?, ?, ?)", (real_id, s['name'], int(s['qty'])))

        conn.execute("DELETE FROM product_images WHERE product_id = ?", (real_id,))
        for img in data.get('sub_images', []):
            if img.strip():
                conn.execute("INSERT INTO product_images (product_id, hinh_anh) VALUES (?, ?)", (real_id, img))
        hanh_dong = "Sửa Sản Phẩm" if product_id else "Thêm Sản Phẩm Mới"
        log_action(conn, None, hanh_dong, f"Mã SP: {data['ma_sp']} | Tên: {data['ten_sp']}")

        conn.commit()
        return True, "Lưu sản phẩm thành công!"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()