import sqlite3
import os
from flask import Blueprint, render_template, session, request, jsonify
from models.product_model import get_featured_products
from models.voucher_model import apply_smart_voucher

home_bp = Blueprint('home', __name__)

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

@home_bp.route('/home')
@home_bp.route('/')
def index():
    conn = get_db_connection()
    try:
        # 1. Sản phẩm Nổi bật (4 món mới nhất)
        featured_products = get_featured_products(limit=4)
        
        # 2. Sản phẩm YÊU THÍCH NHẤT (Dữ liệu thực từ bảng favorites)
        most_liked = conn.execute("""
            SELECT p.*, COUNT(f.id) as like_count 
            FROM products p 
            LEFT JOIN favorites f ON p.id = f.ma_sp 
            GROUP BY p.id 
            ORDER BY like_count DESC 
            LIMIT 4
        """).fetchall()

        # 3. Sản phẩm BÁN CHẠY NHẤT (Dữ liệu thực từ invoice_details)
        best_sellers = conn.execute("""
            SELECT p.*, SUM(id.so_luong) as total_sold 
            FROM products p 
            JOIN invoice_details id ON p.id = id.ma_sp 
            GROUP BY p.id 
            ORDER BY total_sold DESC 
            LIMIT 4
        """).fetchall()
        
        # 4. Danh mục và Thương hiệu cho Menu
        categories = conn.execute("SELECT id, ten_loai FROM product_categories").fetchall()
        brands = conn.execute("SELECT id, ten_nsx FROM manufacturers").fetchall()
        
    finally:
        conn.close()

    return render_template('user/home.html', 
                           products=featured_products,
                           most_liked=most_liked,
                           best_sellers=best_sellers,
                           categories=categories,
                           brands=brands)

# API Voucher giữ nguyên
@home_bp.route('/api/apply-voucher', methods=['POST'])
def api_apply_voucher():
    data = request.get_json()
    code = data.get('code', '').strip().upper() 
    total = data.get('total', 0)
    success, discount_amount, message = apply_smart_voucher(code, total)
    if success:
        return jsonify({'status': 'success', 'discount': discount_amount, 'message': message})
    return jsonify({'status': 'error', 'message': message})