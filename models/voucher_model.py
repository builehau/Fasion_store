import sqlite3
import os
from datetime import datetime

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def apply_smart_voucher(ma_voucher, tong_tien_don_hang):
    """Thuật toán xử lý Voucher tự động: Check tồn tại, số lượng, hạn sử dụng và điều kiện"""
    conn = get_db_connection()
    try:
        # Tạo bảng nếu chưa có
        conn.execute("""
            CREATE TABLE IF NOT EXISTS vouchers (
                id INTEGER PRIMARY KEY AUTOINCREMENT, ma_voucher TEXT NOT NULL UNIQUE,
                loai_giam TEXT CHECK(loai_giam IN ('Phần trăm', 'Tiền mặt')),
                gia_tri INTEGER NOT NULL, don_toi_thieu INTEGER DEFAULT 0,
                so_luong INTEGER DEFAULT 100, ngay_het_han DATETIME
            )
        """)
        
        voucher = conn.execute("SELECT * FROM vouchers WHERE ma_voucher = ?", (ma_voucher,)).fetchone()
        
        if not voucher: return False, 0, "Mã giảm giá không tồn tại!"
        voucher = dict(voucher)
        if voucher['so_luong'] <= 0: return False, 0, "Mã này đã hết lượt sử dụng!"
        if voucher['ngay_het_han']:
            ngay_het_han = datetime.strptime(voucher['ngay_het_han'][:10], '%Y-%m-%d')
            if datetime.now() > ngay_het_han: return False, 0, "Mã giảm giá đã hết hạn!"
        if tong_tien_don_hang < voucher['don_toi_thieu']:
            return False, 0, f"Đơn hàng phải từ {voucher['don_toi_thieu']:,}đ để áp dụng!"
            
        tien_giam = int(tong_tien_don_hang * (voucher['gia_tri'] / 100)) if voucher['loai_giam'] == 'Phần trăm' else voucher['gia_tri']
        if tien_giam > tong_tien_don_hang: tien_giam = tong_tien_don_hang
            
        return True, tien_giam, f"Áp dụng thành công! Bạn được giảm {tien_giam:,}đ"
    finally:
        conn.close()