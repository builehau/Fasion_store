import sqlite3
import os

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_revenue_report(start_date=None, end_date=None, year=None):
    conn = get_db_connection()
    try:
        # --- TỰ ĐỘNG SỬA LỖI: Thêm cột gia_nhap nếu DB chưa có ---
        try:
            conn.execute("ALTER TABLE products ADD COLUMN gia_nhap INTEGER DEFAULT 0")
            conn.commit()
        except:
            pass # Bỏ qua nếu cột đã tồn tại
        # -------------------------------------------------------

        filter_sql = "1=1"
        params = []
        
        # Ưu tiên lọc theo Năm nếu có, nếu không thì theo Khoảng ngày
        if year:
            filter_sql = "strftime('%Y', ngay_lap) = ?"
            params = [str(year)]
        elif start_date and end_date:
            filter_sql = "date(ngay_lap) BETWEEN date(?) AND date(?)"
            params = [start_date, end_date]

        # 1. Các chỉ số KPI (Thực thu, Đang chờ, Tổng cộng)
        total = conn.execute(f"SELECT SUM(tong_tien) FROM invoices WHERE trang_thai != 'Đã hủy' AND {filter_sql}", params).fetchone()[0] or 0
        shipped = conn.execute(f"SELECT SUM(tong_tien) FROM invoices WHERE trang_thai = 'Đã thanh toán' AND {filter_sql}", params).fetchone()[0] or 0
        pending = conn.execute(f"SELECT SUM(tong_tien) FROM invoices WHERE trang_thai = 'Chờ thanh toán' AND {filter_sql}", params).fetchone()[0] or 0

        # 2. Tính Lợi Nhuận Gộp
        profit = conn.execute(f"""
            SELECT SUM(d.so_luong * (d.gia_ban - IFNULL(p.gia_nhap, 0))) 
            FROM invoice_details d
            JOIN invoices i ON d.ma_hd = i.id
            JOIN products p ON d.ma_sp = p.id
            WHERE i.trang_thai = 'Đã thanh toán' AND {filter_sql}
        """, params).fetchone()[0] or 0

        # 3. Biểu đồ Doanh thu (Theo thời gian)
        if year: # Lọc theo năm thì gom nhóm theo Tháng
            daily_query = f"""
                SELECT strftime('%m/%Y', ngay_lap) as label, SUM(tong_tien) as val
                FROM invoices 
                WHERE trang_thai = 'Đã thanh toán' AND {filter_sql}
                GROUP BY strftime('%m', ngay_lap) ORDER BY label ASC
            """
        else: # Lọc mặc định hoặc lọc theo ngày thì gom nhóm theo Ngày
            daily_query = f"""
                SELECT date(ngay_lap) as label, SUM(tong_tien) as val
                FROM invoices 
                WHERE trang_thai = 'Đã thanh toán' AND {filter_sql}
                GROUP BY label ORDER BY label ASC
            """
        daily_data = [dict(row) for row in conn.execute(daily_query, params).fetchall()]

        # 4. Biểu đồ Doanh thu theo Danh mục sản phẩm
        cat_query = f"""
            SELECT c.ten_loai as label, SUM(d.so_luong * d.gia_ban) as val
            FROM invoice_details d
            JOIN invoices i ON d.ma_hd = i.id
            JOIN products p ON d.ma_sp = p.id
            LEFT JOIN product_categories c ON p.loai_sp = c.id
            WHERE i.trang_thai = 'Đã thanh toán' AND {filter_sql}
            GROUP BY c.id ORDER BY val DESC
        """
        cat_data = [dict(row) for row in conn.execute(cat_query, params).fetchall()]

        # 5. Biểu đồ cố định: Tổng quan 12 tháng gần nhất
        monthly_query = """
            SELECT strftime('%m/%Y', ngay_lap) as label, SUM(tong_tien) as val
            FROM invoices WHERE trang_thai = 'Đã thanh toán'
            GROUP BY strftime('%Y-%m', ngay_lap) ORDER BY strftime('%Y-%m', ngay_lap) ASC LIMIT 12
        """
        monthly_data = [dict(row) for row in conn.execute(monthly_query).fetchall()]

        # 6. Lấy danh sách các năm đang có trong CSDL
        years = [row['y'] for row in conn.execute("SELECT DISTINCT strftime('%Y', ngay_lap) as y FROM invoices WHERE ngay_lap IS NOT NULL ORDER BY y DESC").fetchall() if row['y']]

        return total, shipped, pending, profit, daily_data, monthly_data, cat_data, years
    finally:
        conn.close()