from flask import Flask
from flask import Flask, render_template, session
from controllers.auth_controller import auth_bp
from controllers.home_controller import home_bp
from controllers.product_controller import product_bp
from controllers.profile_controller import profile_bp
from controllers.cart_controller import cart_bp
from controllers.checkout_controller import checkout_bp
from controllers.admin_order_controller import admin_order_bp
from controllers.admin_product_controller import admin_product_bp
from controllers.admin_manufacturer_controller import admin_nsx_bp
from controllers.admin_customer_controller import admin_customer_bp
from controllers.admin_employee_controller import admin_emp_bp
from controllers.admin_report_controller import admin_report_bp # Nhập controller mới
from controllers.contact_controller import contact_bp
from controllers.admin_revenue_controller import admin_revenue_bp
from controllers.admin_dashboard_controller import admin_dashboard_bp
from controllers.store_collection_controller import store_collection_bp
from controllers.admin_voucher_controller import admin_voucher_bp
from controllers.admin_audit_controller import admin_audit_bp
from controllers.user_pages_controller import user_pages_bp

app = Flask(__name__)
# Thiết lập secret key bắt buộc để dùng flash messages và session
app.config['SECRET_KEY'] = 'mot_chuoi_bi_mat_bat_ky_cua_ban' 

# Đăng ký Blueprint
app.register_blueprint(auth_bp)
app.register_blueprint(home_bp)
app.register_blueprint(product_bp)
app.register_blueprint(profile_bp)
app.register_blueprint(cart_bp)
app.register_blueprint(checkout_bp)
app.register_blueprint(admin_order_bp)
app.register_blueprint(admin_product_bp)
app.register_blueprint(admin_nsx_bp)
app.register_blueprint(admin_customer_bp)
app.register_blueprint(admin_emp_bp)
app.register_blueprint(admin_report_bp)
app.register_blueprint(contact_bp)
app.register_blueprint(admin_revenue_bp)
app.register_blueprint(admin_dashboard_bp)
app.register_blueprint(store_collection_bp)
app.register_blueprint(admin_voucher_bp)
app.register_blueprint(admin_audit_bp)
app.register_blueprint(user_pages_bp)
if __name__ == '__main__':
    app.run(debug=True)
    


