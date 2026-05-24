from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify
from models.voucher_model import apply_smart_voucher
from models.checkout_model import get_checkout_info, get_buy_now_info, process_order

checkout_bp = Blueprint('checkout', __name__)

@checkout_bp.route('/checkout')
def checkout():
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id:
        return redirect(url_for('auth.login', next=request.url))
    
    # Kiểm tra xem có phải là MUA NGAY không
    is_buy_now = request.args.get('buy_now') == 'true'
    
    if is_buy_now:
        product_id = request.args.get('product_id')
        size = request.args.get('size')
        qty = request.args.get('qty')
        customer, cart, items = get_buy_now_info(customer_id, product_id, qty, size)
    else:
        customer, cart, items = get_checkout_info(customer_id)
        if not cart or not items:
            return redirect(url_for('cart.cart'))
            
    return render_template('user/checkout.html', customer=customer, cart=cart, items=items)

@checkout_bp.route('/api/checkout/process', methods=['POST'])
def api_process_checkout():
    customer_id = session.get('user_id') or session.get('customer_id')
    if not customer_id: return jsonify({'status': 'unauthorized'}), 401
    
    data = request.get_json()
    phuong_thuc_tt = data.get('payment_method')
    dia_chi = data.get('address')
    
    is_buy_now = data.get('is_buy_now', False)
    buy_now_data = data.get('buy_now_data', None)
    
    success, message = process_order(customer_id, phuong_thuc_tt, dia_chi, is_buy_now, buy_now_data)
    
    if success:
        return jsonify({'status': 'success', 'message': message})
    else:
        return jsonify({'status': 'error', 'message': message}), 400
    
@checkout_bp.route('/api/apply-voucher', methods=['POST'])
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