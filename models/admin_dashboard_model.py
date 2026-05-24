import sqlite3
import os
from datetime import datetime

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_dashboard_data():
    conn = get_db_connection()
    try:
        # 1. Doanh thu hôm nay
        today = datetime.now().strftime('%Y-%m-%d')
        revenue_today = conn.execute("SELECT SUM(tong_tien) FROM invoices WHERE date(ngay_lap) = ? AND trang_thai = 'Đã thanh toán'", (today,)).fetchone()[0] or 0
        
        # 2. Đơn hàng mới hôm nay
        orders_today = conn.execute("SELECT COUNT(id) FROM invoices WHERE date(ngay_lap) = ?", (today,)).fetchone()[0] or 0
        
        # 3. Tổng số khách hàng
        total_customers = conn.execute("SELECT COUNT(id) FROM customers").fetchone()[0] or 0
        
        # 4. Sản phẩm sắp hết hàng (< 10 chiếc)
        low_stock_count = conn.execute("SELECT COUNT(id) FROM products WHERE so_luong < 10 AND trang_thai = 'Đang bán'").fetchone()[0] or 0

        # 5. Top 5 đơn hàng mới nhất
        recent_orders = conn.execute("""
            SELECT i.*, c.ten_kh 
            FROM invoices i 
            JOIN customers c ON i.ma_kh = c.id 
            ORDER BY i.ngay_lap DESC LIMIT 5
        """).fetchall()

        # 6. Dữ liệu biểu đồ doanh thu 7 ngày gần nhất
        chart_query = """
            SELECT date(ngay_lap) as date_label, SUM(tong_tien) as val
            FROM invoices 
            WHERE trang_thai = 'Đã thanh toán'
            GROUP BY date_label ORDER BY date_label DESC LIMIT 7
        """
        chart_data = [dict(row) for row in conn.execute(chart_query).fetchall()]
        chart_data.reverse() # Đảo lại để hiện từ cũ đến mới

        return revenue_today, orders_today, total_customers, low_stock_count, recent_orders, chart_data
    finally:
        conn.close()