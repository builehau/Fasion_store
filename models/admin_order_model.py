import sqlite3
import os
from utils.smart_helpers import log_action, send_order_email # Import 2 tính năng thông minh vào
import threading # Để gửi email chạy ngầm, không làm đơ web

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_filtered_orders(search='', status='', start_date='', end_date='', month='', year=''):
    conn = get_db_connection()
    try:
        query = "SELECT i.*, c.ten_kh, c.sdt FROM invoices i JOIN customers c ON i.ma_kh = c.id WHERE 1=1"
        params = []
        if search:
            query += " AND (i.ma_hd LIKE ? OR c.ten_kh LIKE ? OR c.sdt LIKE ?)"
            params.extend([f'%{search}%', f'%{search}%', f'%{search}%'])
        if status:
            query += " AND i.trang_thai = ?"
            params.append(status)
        if start_date and end_date:
            query += " AND date(i.ngay_lap) BETWEEN date(?) AND date(?)"
            params.extend([start_date, end_date])
        if month:
            query += " AND strftime('%m', i.ngay_lap) = ?"
            params.append(f"{int(month):02d}")
        if year:
            query += " AND strftime('%Y', i.ngay_lap) = ?"
            params.append(str(year))

        query += " ORDER BY i.ngay_lap DESC"
        orders = [dict(row) for row in conn.execute(query, params).fetchall()]
        years = [row['y'] for row in conn.execute("SELECT DISTINCT strftime('%Y', ngay_lap) as y FROM invoices WHERE ngay_lap IS NOT NULL ORDER BY y DESC").fetchall() if row['y']]
        return orders, years
    finally:
        conn.close()

def get_order_by_id(order_id):
    """Lấy chi tiết 1 đơn hàng cụ thể kèm danh sách sản phẩm bên trong & CẢNH BÁO BOM HÀNG"""
    conn = get_db_connection()
    try:
        order_query = "SELECT i.*, c.ten_kh, c.sdt, c.dia_chi as dia_chi_kh, c.email FROM invoices i JOIN customers c ON i.ma_kh = c.id WHERE i.id = ?"
        order_row = conn.execute(order_query, (order_id,)).fetchone()
        
        if not order_row: return None
        order = dict(order_row)
        
        # --- LOGIC NHẬN DIỆN BOM HÀNG ---
        cancel_count = conn.execute("SELECT COUNT(*) FROM invoices WHERE ma_kh = ? AND trang_thai = 'Đã hủy'", (order['ma_kh'],)).fetchone()[0]
        order['is_fraud_warning'] = True if cancel_count >= 2 else False
        order['cancel_history_count'] = cancel_count
        # --------------------------------

        items_query = "SELECT d.*, p.ten_sp, p.hinh_anh, p.ma_sp FROM invoice_details d JOIN products p ON d.ma_sp = p.id WHERE d.ma_hd = ?"
        order['items'] = [dict(row) for row in conn.execute(items_query, (order_id,)).fetchall()]
        return order
    finally:
        conn.close()


def update_order_status(order_id, new_status, emp_id=1):
    """Cập nhật trạng thái đơn hàng + Ghi Log + Gửi Email tự động"""
    conn = get_db_connection()
    try:
        # 1. Cập nhật trạng thái
        conn.execute("UPDATE invoices SET trang_thai = ? WHERE id = ?", (new_status, order_id))
        
        # 2. Lấy thông tin đơn hàng để xử lý tiếp
        order_info = conn.execute("""
            SELECT i.ma_hd, c.ten_kh, c.email 
            FROM invoices i JOIN customers c ON i.ma_kh = c.id 
            WHERE i.id = ?
        """, (order_id,)).fetchone()
        
        if order_info:
            # 3. Tính năng: Ghi Nhật Ký Giám Sát (Audit Log)
            chi_tiet = f"Chuyển trạng thái đơn {order_info['ma_hd']} thành: {new_status}"
            log_action(conn, emp_id, "Cập nhật Đơn hàng", chi_tiet)
            
            # 4. Tính năng: Gửi Email Tự động (Chạy bằng luồng riêng để web không bị lag)
            if order_info['email']:
                email_thread = threading.Thread(
                    target=send_order_email, 
                    args=(order_info['email'], order_info['ten_kh'], order_info['ma_hd'], new_status)
                )
                email_thread.start()
                
        conn.commit()
        return True
    except Exception as e:
        print("Lỗi update order:", e)
        return False
    finally:
        conn.close()