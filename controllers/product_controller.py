from flask import Blueprint, render_template, request, session, flash, redirect, url_for
from models.product_model import get_filtered_products, get_categories_with_count, get_brands, get_product_by_id, get_related_products

product_bp = Blueprint('product', __name__)


@product_bp.route('/products')
def products():
    # 1. Lấy các tham số từ URL (request.args)
    search = request.args.get('search', '')
    category_id = request.args.get('category', type=int)
    brand_id = request.args.get('brand', type=int)
    color = request.args.get('color', '')
    sort_by = request.args.get('sort', 'default')
    page = request.args.get('page', 1, type=int)
    
    limit = 9 # 10 sản phẩm mỗi trang

    # 2. Truy vấn dữ liệu từ CSDL
    categories = get_categories_with_count()
    brands = get_brands()
    products_list, total_pages = get_filtered_products(
        search, category_id, brand_id, color, sort_by, page, limit
    )

    # 3. Danh sách màu sắc cứng (Hoặc bạn có thể query `SELECT DISTINCT mau_sac` từ DB)
    colors = ['Trắng', 'Đen', 'Xanh navy', 'Xám', 'Be', 'Nâu', 'Xanh rêu']

    # 4. Render giao diện
    return render_template('user/products.html', 
                           products=products_list, 
                           categories=categories, 
                           brands=brands,
                           colors=colors,
                           total_pages=total_pages,
                           current_page=page,
                           # Trả lại các giá trị bộ lọc để giao diện giữ nguyên trạng thái
                           search=search, category_id=category_id, 
                           brand_id=brand_id, color=color, sort_by=sort_by)


@product_bp.route('/product/<int:product_id>')
def product_detail(product_id):
    # 1. Gọi Model lấy chi tiết sản phẩm
    product = get_product_by_id(product_id)
    
    # Nếu truy cập ID không tồn tại
    if not product:
        flash("Sản phẩm không tồn tại hoặc đã ngừng kinh doanh.", "error")
        return redirect(url_for('product.products'))
        
    # 2. Lấy danh sách 4 sản phẩm liên quan cùng loại
    related_products = get_related_products(product['loai_sp'], product_id, limit=4)
    
    # 3. Render giao diện chi tiết
    return render_template('user/product_detail.html', product=product, related_products=related_products)