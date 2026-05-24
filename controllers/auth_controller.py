from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from models.customer_model import get_customer_by_email, create_customer
from models.admin_model import get_employee_by_email 
from werkzeug.security import check_password_hash

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    # ... (Giữ nguyên code phần đăng ký cũ của bạn) ...
    pass

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        next_url = request.form.get('next')

        # 1. KIỂM TRA QUYỀN ADMIN / NHÂN VIÊN TRƯỚC
        admin = get_employee_by_email(email)
        if admin:
            if admin['password'] == password or check_password_hash(admin['password'], password):
                session['admin_id'] = admin['id_nv']
                session['admin_email'] = admin['email']
                session['role'] = 'admin'
                
                # Lấy tên thật và chức vụ thật từ câu lệnh JOIN SQL ở Bước 1
                session['employee_name'] = admin['ten_nv'] 
                session['employee_role'] = admin['chuc_vu']
                
                flash("Đăng nhập Admin thành công!", "success")
                return redirect(url_for('admin_dashboard.dashboard')) 

        # 2. NẾU KHÔNG PHẢI ADMIN, KIỂM TRA QUYỀN KHÁCH HÀNG
        customer_row = get_customer_by_email(email)
        if customer_row:
            customer = dict(customer_row)
            if customer['password'] == password or check_password_hash(customer['password'], password):
                session['customer_id'] = customer['id']
                session['customer_name'] = customer['ten_kh']
                session['customer_role'] = customer['loai_kh']
                
                flash("Đăng nhập thành công!", "success")
                if next_url: return redirect(next_url)
                return redirect(url_for('home.index'))

        # 3. NẾU SAI TẤT CẢ
        flash("Email hoặc mật khẩu không chính xác!", "error")
        return redirect(url_for('auth.login', next=next_url))

    next_url = request.args.get('next')
    return render_template('user/login.html', next_url=next_url)

@auth_bp.route('/logout')
def logout():
    session.clear() 
    flash("Bạn đã đăng xuất thành công.", "success")
    return redirect(url_for('auth.login'))