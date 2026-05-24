import sqlite3
import os
from flask import Blueprint, render_template, request, jsonify, session
from models.admin_report_model import get_detailed_report_data, update_feedback_status
from utils.smart_helpers import log_action

admin_report_bp = Blueprint('admin_report', __name__, url_prefix='/admin')

def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'store.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

@admin_report_bp.route('/reports')
def view_reports():
    order_status, emp_progress, feedbacks, revenue, customers = get_detailed_report_data()
    
    return render_template('admin/reports.html',
                           order_status=order_status,
                           emp_progress=emp_progress,
                           feedbacks=feedbacks,
                           revenue=revenue,
                           customers=customers)

@admin_report_bp.route('/api/feedback/reply', methods=['POST'])
def api_reply_feedback():
    data = request.get_json()
    fb_id = data.get('id')
    reply_content = data.get('reply_content', 'Quản trị viên đã tiếp nhận, kiểm tra và xử lý xong báo cáo của bạn. Cảm ơn bạn đã đóng góp ý kiến!')
    
    if update_feedback_status(fb_id):
        conn = get_db_connection()
        try:
            # 1. TÌM ID KHÁCH HÀNG VÀ GỬI THÔNG BÁO
            fb = conn.execute("SELECT customer_id, chu_de FROM feedbacks WHERE id = ?", (fb_id,)).fetchone()
            if fb and fb['customer_id']:
                conn.execute("""
                    INSERT INTO notifications (customer_id, title, content) 
                    VALUES (?, ?, ?)
                """, (fb['customer_id'], f"Phản hồi về: {fb['chu_de']}", reply_content))
            
            # 2. GHI NHẬT KÝ HỆ THỐNG
            log_action(conn, None, "Phản hồi báo cáo", f"Đã trả lời Report ID: {fb_id}")
            conn.commit()
        except Exception as e:
            print("Lỗi khi gửi thông báo/nhật ký:", e)
        finally:
            conn.close()
            
        return jsonify({'status': 'success', 'message': 'Đã phản hồi và gửi thông báo cho khách!'})
        
    return jsonify({'status': 'error', 'message': 'Lỗi cập nhật trạng thái!'}), 500