from flask import Blueprint, render_template, request
from models.store_collection_model import get_shop_data

store_collection_bp = Blueprint('store_collection', __name__)

@store_collection_bp.route('/collections')
def collections():
    category_id = request.args.get('category')
    brand_id = request.args.get('brand')
    sort_by = request.args.get('sort', 'newest')
    
    try:
        page = int(request.args.get('page', 1))
    except ValueError:
        page = 1

    products, categories, brands, total_pages = get_shop_data(category_id, brand_id, sort_by, page)

    return render_template('user/collections.html', 
                           products=products, 
                           categories=categories, 
                           brands=brands,
                           current_page=page, 
                           total_pages=total_pages,
                           curr_cat=category_id,
                           curr_brand=brand_id,
                           curr_sort=sort_by)