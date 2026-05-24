import time
from models.db import get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash

# ==============================================================
# 1. CÁC HÀM CŨ CỦA BẠN (DÀNH CHO ĐĂNG NHẬP / ĐĂNG KÝ)
# ==============================================================

def get_customer_by_email(email):
    """Kiểm tra xem email đã tồn tại trong hệ thống chưa"""
    conn = get_db_connection()
    customer = conn.execute("SELECT * FROM customers WHERE email = ?", (email,)).fetchone()
    conn.close()
    return customer

def create_customer(fullname, email, password):
    """Tạo khách hàng mới"""
    conn = get_db_connection()
    
    # Mã hóa mật khẩu để bảo mật
    hashed_password = generate_password_hash(password)
    
    # Tạo mã khách hàng tự động (VD: KH + timestamp để đảm bảo không trùng)
    ma_kh = f"KH{int(time.time())}"
    loai_kh = "Thường" # Giá trị mặc định theo CHECK(loai_kh IN ('VIP', 'Thường'))
    
    try:
        conn.execute('''
            INSERT INTO customers (ma_kh, ten_kh, email, password, loai_kh)
            VALUES (?, ?, ?, ?, ?)
        ''', (ma_kh, fullname, email, hashed_password, loai_kh))
        conn.commit()
        return True
    except Exception as e:
        print(f"Lỗi khi tạo user: {e}")
        return False
    finally:
        conn.close()

# ==============================================================
# 2. CÁC HÀM MỚI (DÀNH CHO TRANG HỒ SƠ & CẬP NHẬT TÀI KHOẢN)
# ==============================================================

def get_customer_by_id(customer_id):
    """Lấy thông tin khách hàng hiển thị lên trang Hồ Sơ"""
    conn = get_db_connection()
    try:
        customer = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
        return dict(customer) if customer else None
    except Exception as e:
        print(f"Lỗi lấy thông tin KH theo ID: {e}")
        return None
    finally:
        conn.close()

def update_customer_info(customer_id, ten_kh, sdt, email, dia_chi):
    """Cập nhật thông tin cá nhân vào CSDL từ trang Hồ sơ"""
    conn = get_db_connection()
    try:
        conn.execute("""
            UPDATE customers 
            SET ten_kh = ?, sdt = ?, email = ?, dia_chi = ?
            WHERE id = ?
        """, (ten_kh, sdt, email, dia_chi, customer_id))
        conn.commit()
        return True
    except Exception as e:
        print(f"Lỗi cập nhật KH: {e}")
        return False
    finally:
        conn.close()
    

def update_customer_password(customer_id, old_password, new_password):
    """Kiểm tra mật khẩu cũ và cập nhật mật khẩu mới"""
    conn = get_db_connection()
    try:
        # 1. Lấy mật khẩu hiện tại trong DB
        user = conn.execute("SELECT password FROM customers WHERE id = ?", (customer_id,)).fetchone()
        if not user or not check_password_hash(user['password'], old_password):
            return False, "Mật khẩu cũ không chính xác"

        # 2. Mã hóa và cập nhật mật khẩu mới
        new_password_hash = generate_password_hash(new_password)
        conn.execute("UPDATE customers SET password = ? WHERE id = ?", (new_password_hash, customer_id))
        conn.commit()
        return True, "Đổi mật khẩu thành công"
    except Exception as e:
        print(f"Lỗi đổi mật khẩu: {e}")
        return False, "Lỗi hệ thống"
    finally:
        conn.close()