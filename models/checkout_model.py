import sqlite3
import os
import time

def get_db_connection():
    base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    db_path = os.path.join(base_dir, 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_checkout_info(customer_id):
    """Thanh toán Giỏ hàng bình thường"""
    conn = get_db_connection()
    try:
        customer = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
        cart = conn.execute("SELECT * FROM carts WHERE ma_kh = ? AND trang_thai = 'Đang xử lý'", (customer_id,)).fetchone()
        
        items = []
        if cart:
            items = conn.execute("""
                SELECT cd.*, p.ten_sp, p.hinh_anh, p.mau_sac 
                FROM cart_details cd 
                JOIN products p ON cd.ma_sp = p.id 
                WHERE cd.ma_gh = ?
            """, (cart['id'],)).fetchall()
            
        return dict(customer) if customer else None, dict(cart) if cart else None, [dict(row) for row in items]
    finally:
        conn.close()

def get_buy_now_info(customer_id, product_id, so_luong, size):
    """Lấy thông tin thanh toán nhanh (Mua Ngay) cho 1 sản phẩm"""
    conn = get_db_connection()
    try:
        customer = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
        product = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        
        if not product: return None, None, []
        
        # Tạo giỏ hàng ảo dùng 1 lần (chỉ để hiển thị)
        tong_tien = product['gia_ban'] * int(so_luong)
        cart = {'tong_tien': tong_tien}
        
        items = [{
            'ma_sp': product_id,
            'ten_sp': product['ten_sp'],
            'hinh_anh': product['hinh_anh'],
            'mau_sac': product['mau_sac'],
            'gia_ban': product['gia_ban'],
            'so_luong': int(so_luong),
            'size': size
        }]
        return dict(customer) if customer else None, cart, items
    finally:
        conn.close()

def process_order(customer_id, phuong_thuc_tt, dia_chi_moi, is_buy_now=False, buy_now_data=None):
    """Xử lý chốt đơn (Hỗ trợ cả Giỏ hàng lẫn Mua Ngay)"""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        ma_hd = f"HD{int(time.time())}"
        loai_hoa_don = "Ship COD" if phuong_thuc_tt == "COD" else "Bank"
        ma_nv = 1 # Mặc định nhân viên hệ thống

        if is_buy_now and buy_now_data:
            # === XỬ LÝ MUA NGAY ===
            product_id = buy_now_data['product_id']
            so_luong = int(buy_now_data['so_luong'])
            size = buy_now_data['size']
            
            product = cursor.execute("SELECT gia_ban FROM products WHERE id = ?", (product_id,)).fetchone()
            tong_tien = product['gia_ban'] * so_luong
            
            cursor.execute("INSERT INTO carts (ma_kh, tong_tien, trang_thai) VALUES (?, ?, 'Đã thanh toán')", (customer_id, tong_tien))
            cart_id = cursor.lastrowid

            cursor.execute("""
                INSERT INTO invoices (ma_hd, ma_kh, ma_gh, tong_tien, trang_thai, phuong_thuc_tt, loai_hoa_don, ma_nv)
                VALUES (?, ?, ?, ?, 'Chờ thanh toán', ?, ?, ?)
            """, (ma_hd, customer_id, cart_id, tong_tien, phuong_thuc_tt, loai_hoa_don, ma_nv))
            invoice_id = cursor.lastrowid
            
            cursor.execute("INSERT INTO invoice_details (ma_hd, ma_sp, so_luong, gia_ban, size) VALUES (?, ?, ?, ?, ?)", 
                           (invoice_id, product_id, so_luong, product['gia_ban'], size))
            
            # TRỪ KHO KHI MUA NGAY
            cursor.execute("UPDATE products SET so_luong = so_luong - ? WHERE id = ?", (so_luong, product_id))

        else:
            # === XỬ LÝ GIỎ HÀNG BÌNH THƯỜNG ===
            cart = cursor.execute("SELECT * FROM carts WHERE ma_kh = ? AND trang_thai = 'Đang xử lý'", (customer_id,)).fetchone()
            if not cart or cart['tong_tien'] == 0: return False, "Giỏ hàng trống!"

            cursor.execute("""
                INSERT INTO invoices (ma_hd, ma_kh, ma_gh, tong_tien, trang_thai, phuong_thuc_tt, loai_hoa_don, ma_nv)
                VALUES (?, ?, ?, ?, 'Chờ thanh toán', ?, ?, ?)
            """, (ma_hd, customer_id, cart['id'], cart['tong_tien'], phuong_thuc_tt, loai_hoa_don, ma_nv))
            invoice_id = cursor.lastrowid

            items = cursor.execute("SELECT * FROM cart_details WHERE ma_gh = ?", (cart['id'],)).fetchall()
            for item in items:
                cursor.execute("INSERT INTO invoice_details (ma_hd, ma_sp, so_luong, gia_ban, size) VALUES (?, ?, ?, ?, ?)", 
                               (invoice_id, item['ma_sp'], item['so_luong'], item['gia_ban'], item['size']))
                
                # TRỪ KHO TỪNG SẢN PHẨM TRONG GIỎ HÀNG
                cursor.execute("UPDATE products SET so_luong = so_luong - ? WHERE id = ?", (item['so_luong'], item['ma_sp']))

            # Khóa giỏ hàng lại
            cursor.execute("UPDATE carts SET trang_thai = 'Đã thanh toán' WHERE id = ?", (cart['id'],))

        # Cập nhật địa chỉ khách hàng
        if dia_chi_moi:
            cursor.execute("UPDATE customers SET dia_chi = ? WHERE id = ?", (dia_chi_moi, customer_id))

        conn.commit()
        return True, "Đặt hàng thành công!"
    except Exception as e:
        print(f"Lỗi thanh toán: {e}")
        return False, "Lỗi hệ thống khi thanh toán"
    finally:
        conn.close()