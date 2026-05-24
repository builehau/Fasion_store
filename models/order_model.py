import sqlite3
import os

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_user_orders(customer_id):
    conn = get_db_connection()
    invoices = conn.execute("SELECT * FROM invoices WHERE ma_kh = ? ORDER BY ngay_lap DESC", (customer_id,)).fetchall()
    orders = []
    for inv in invoices:
        inv_dict = dict(inv)
        details = conn.execute("SELECT d.*, p.ten_sp, p.hinh_anh, p.mau_sac FROM invoice_details d JOIN products p ON d.ma_sp = p.id WHERE d.ma_hd = ?", (inv['id'],)).fetchall()
        inv_dict['items'] = [dict(d) for d in details]
        orders.append(inv_dict)
    return orders

def cancel_order(order_id, customer_id):
    conn = get_db_connection()
    try:
        order = conn.execute("SELECT * FROM invoices WHERE id = ? AND ma_kh = ?", (order_id, customer_id)).fetchone()
        if not order or order['trang_thai'] in ['Đã hủy', 'Yêu cầu hủy']: return False, "Lỗi"
        new_st = 'Đã hủy' if order['phuong_thuc_tt'] == 'COD' else 'Yêu cầu hủy'
        conn.execute("UPDATE invoices SET trang_thai = ? WHERE id = ?", (new_st, order_id))
        conn.commit()
        return True, "Thành công"
    finally:
        conn.close()