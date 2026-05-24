import sqlite3
import os

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_detailed_report_data():
    conn = get_db_connection()
    try:
        # 1. Tình trạng đơn hàng (Doughnut Chart)
        status_query = "SELECT trang_thai, COUNT(id) as count FROM invoices GROUP BY trang_thai"
        order_status = [dict(row) for row in conn.execute(status_query).fetchall()]

        # 2. Tiến độ làm việc nhân viên (Horizontal Bar Chart)
        # Đếm số hóa đơn mỗi nhân viên đã thực hiện
        emp_query = """
            SELECT e.ten_nv, COUNT(i.id) as count 
            FROM employees e
            LEFT JOIN invoices i ON e.id = i.ma_nv
            GROUP BY e.id
            ORDER BY count DESC
        """
        emp_progress = [dict(row) for row in conn.execute(emp_query).fetchall()]

        # 3. Danh sách phản hồi mới nhất
        fb_query = "SELECT * FROM feedbacks ORDER BY ngay_gui DESC LIMIT 5"
        feedbacks = [dict(row) for row in conn.execute(fb_query).fetchall()]

        # 4. Các con số KPI nhanh
        total_revenue = conn.execute("SELECT SUM(tong_tien) FROM invoices WHERE trang_thai='Đã thanh toán'").fetchone()[0] or 0
        total_customers = conn.execute("SELECT COUNT(id) FROM customers").fetchone()[0] or 0

        return order_status, emp_progress, feedbacks, total_revenue, total_customers
    finally:
        conn.close()

def update_feedback_status(fb_id, status='Đã xử lý'):
    conn = get_db_connection()
    try:
        conn.execute("UPDATE feedbacks SET trang_thai = ? WHERE id = ?", (status, fb_id))
        conn.commit()
        return True
    finally:
        conn.close()