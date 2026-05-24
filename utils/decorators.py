from functools import wraps
from flask import session, flash, redirect, url_for

def role_required(*allowed_roles):
    """Decorator kiểm tra quyền truy cập dựa vào chức vụ nhân viên"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # 1. Kiểm tra xem đã đăng nhập chưa
            if 'admin_id' not in session:
                flash('Vui lòng đăng nhập vào hệ thống quản trị!', 'error')
                return redirect(url_for('auth.login'))
            
            user_role = session.get('employee_role')
            
            # 2. 'Quản lý' có toàn quyền (Bypass check)
            if user_role == 'Quản lý':
                return f(*args, **kwargs)
            
            # 3. Kiểm tra các quyền khác
            if user_role not in allowed_roles:
                flash('Truy cập bị từ chối! Bạn không có quyền xem trang này.', 'error')
                
                # Chuyển hướng về trang làm việc tương ứng với chức vụ
                if user_role == 'NV xác nhận đơn':
                    return redirect('/admin/orders')
                elif user_role == 'NV Kho':
                    return redirect('/admin/products')
                else:
                    return redirect('/login')
                    
            return f(*args, **kwargs)
        return decorated_function
    return decorator