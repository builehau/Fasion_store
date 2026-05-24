from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify
from models.voucher_model import apply_smart_voucher
from models.cart_model import add_to_cart, get_cart_items, update_item_qty, remove_item

cart_bp = Blueprint('cart', __name__)

@cart_bp.route('/cart')
def cart():
    # Lấy ID người dùng (Tùy theo hệ thống của bạn lưu là user_id hay customer_id)
    customer_id = session.get('user_id') or session.get('customer_id')
    
    if not customer_id:
        return redirect(url_for('auth.login', next='/cart'))
    
    items, tong_tien = get_cart_items(customer_id)
    
    # Tính tổng số lượng sản phẩm
    total_qty = sum(item['so_luong'] for item in items)
    
    return render_template('user/cart.html', items=items, tong_tien=tong_tien, total_qty=total_qty)

@cart_bp.route('/api/cart/add', methods=['POST'])
def api_add_to_cart():
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id:
        return jsonify({'status': 'unauthorized', 'message': 'Vui lòng đăng nhập!'}), 401
    
    data = request.get_json()
    product_id = data.get('product_id')
    size = data.get('size')
    quantity = int(data.get('quantity', 1))

    if add_to_cart(customer_id, product_id, quantity, size):
        return jsonify({'status': 'success', 'message': 'Đã thêm vào giỏ hàng!'})
    return jsonify({'status': 'error', 'message': 'Lỗi thêm giỏ hàng'}), 500

@cart_bp.route('/api/cart/update', methods=['POST'])
def api_update_qty():
    data = request.get_json()
    update_item_qty(data['detail_id'], data['qty'])
    return jsonify({'status': 'success'})

@cart_bp.route('/api/cart/remove', methods=['POST'])
def api_remove_item():
    data = request.get_json()
    remove_item(data['detail_id'])
    return jsonify({'status': 'success'})


@cart_bp.route('/api/apply-voucher', methods=['POST'])
def api_apply_voucher():
    data = request.get_json()
    
    # SỬA LỖI Ở ĐÂY: Dùng .strip().upper() để cắt khoảng trắng và ÉP CHỮ IN HOA
    code = data.get('code', '').strip().upper() 
    total = data.get('total', 0)
    
    # Gọi thuật toán kiểm tra Voucher
    success, discount_amount, message = apply_smart_voucher(code, total)
    
    if success:
        # Tương lai: Lưu số tiền giảm vào session để lúc thanh toán trừ đi
        # session['discount_amount'] = discount_amount 
        return jsonify({'status': 'success', 'discount': discount_amount, 'message': message})
    
    return jsonify({'status': 'error', 'message': message})