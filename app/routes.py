# author: Danila "akshin_" Axyonov

from flask import Blueprint, current_app, request, jsonify
from http import HTTPStatus
from . import db
from math import isfinite

main_bp = Blueprint('main', __name__)
api_bp = Blueprint('api', __name__, url_prefix='/api')

@main_bp.route('/')
def index():
    return current_app.send_static_file('index.html'), HTTPStatus.OK

@api_bp.route('/categories', methods=('GET',))
def get_categories():
    return jsonify(db.get_categories()), HTTPStatus.OK

@api_bp.route('/categories', methods=('POST',))
def add_category():
    data = request.get_json()
    if not isinstance(data, dict):
        return jsonify({'error': 'Invalid JSON body'}), HTTPStatus.BAD_REQUEST

    name = data.get('name')
    if not isinstance(name, str) or not name.strip():
        return jsonify({'error': 'Invalid name'}), HTTPStatus.BAD_REQUEST
    name = name.strip()

    category_id = db.add_category(name)
    return jsonify({
        'id': category_id,
        'name': name
    }), HTTPStatus.CREATED

def _parse_number(value, name, conversion):
    if value is None:
        return None

    try:
        number = conversion(value)
    except (ValueError, TypeError):
        raise ValueError(f'Invalid {name}')

    if isinstance(number, float) and not isfinite(number):
        raise ValueError(f'Invalid {name}')

    return number

@api_bp.route('/products', methods=('GET',))
def get_products():
    try:
        category_id = _parse_number(request.args.get('category_id'), 'category_id', int)
        min_price = _parse_number(request.args.get('min_price'), 'min_price', float)
        max_price = _parse_number(request.args.get('max_price'), 'max_price', float)
        limit = _parse_number(request.args.get('limit'), 'limit', int)
        offset = _parse_number(request.args.get('offset'), 'offset', int)
    except ValueError as error:
        return jsonify({'error': str(error)}), HTTPStatus.BAD_REQUEST
    name = request.args.get('name')
    limit = limit if limit is not None else 20
    offset = offset if offset is not None else 0

    if category_id is not None and category_id <= 0:
        return jsonify({'error': 'Invalid category_id'}), HTTPStatus.BAD_REQUEST
    if name is not None:
        name = name.strip() or None
    if min_price is not None and min_price < 0:
        return jsonify({'error': 'Invalid min_price'}), HTTPStatus.BAD_REQUEST
    if max_price is not None and max_price < 0:
        return jsonify({'error': 'Invalid max_price'}), HTTPStatus.BAD_REQUEST
    if limit <= 0 or offset < 0:
        return jsonify({'error': 'Invalid pagination parameters'}), HTTPStatus.BAD_REQUEST

    filters = {
        'category_id': category_id,
        'name': name,
        'min_price': min_price,
        'max_price': max_price
    }
    products = db.get_products(limit=limit, offset=offset, **filters)
    total = db.get_products_count(**filters)

    return jsonify({
        'products': products,
        'pagination': {
            'total': total,
            'limit': limit,
            'offset': offset
        }
    }), HTTPStatus.OK

@api_bp.route('/products/<int:product_id>', methods=('GET',))
def get_product(product_id):
    if product_id <= 0:
        return jsonify({'error': 'Invalid product_id'}), HTTPStatus.BAD_REQUEST

    product = db.get_product(product_id)
    if product is None:
        return jsonify({'error': 'Product not found'}), HTTPStatus.NOT_FOUND

    return jsonify(product), HTTPStatus.OK

@api_bp.route('/products', methods=('POST',))
def add_product():
    data = request.get_json()
    if not isinstance(data, dict):
        return jsonify({'error': 'Invalid JSON body'}), HTTPStatus.BAD_REQUEST

    category_id = data.get('category_id')
    price = data.get('price')
    stock = data.get('stock')
    name = data.get('name')
    description = data.get('description')

    if not isinstance(category_id, int) or isinstance(category_id, bool) or category_id <= 0:
        return jsonify({'error': 'Invalid category_id'}), HTTPStatus.BAD_REQUEST
    if db.get_category(category_id) is None:
        return jsonify({'error': 'Category not found'}), HTTPStatus.BAD_REQUEST

    if not isinstance(name, str) or not name.strip():
        return jsonify({'error': 'Invalid name'}), HTTPStatus.BAD_REQUEST
    name = name.strip()

    if not isinstance(price, (float, int)) or isinstance(price, bool) or not isfinite(price) or price < 0:
        return jsonify({'error': 'Invalid price'}), HTTPStatus.BAD_REQUEST
    if not isinstance(stock, int) or isinstance(stock, bool) or stock < 0:
        return jsonify({'error': 'Invalid stock'}), HTTPStatus.BAD_REQUEST

    if description is not None:
        if not isinstance(description, str):
            return jsonify({'error': 'Invalid description'}), HTTPStatus.BAD_REQUEST
        description = description.strip() or None

    product_id = db.add_product(category_id, name, price, stock, description)
    return jsonify({
        'id': product_id,
        'category_id': category_id,
        'name': name,
        'price': price,
        'stock': stock,
        'description': description
    }), HTTPStatus.CREATED

@api_bp.route('/products/<int:product_id>', methods=('PATCH',))
def update_product(product_id):
    if product_id <= 0:
        return jsonify({'error': 'Invalid product_id'}), HTTPStatus.BAD_REQUEST

    data = request.get_json()
    if not isinstance(data, dict):
        return jsonify({'error': 'Invalid JSON body'}), HTTPStatus.BAD_REQUEST
    if not data:
        return jsonify({'error': 'Empty update body'}), HTTPStatus.BAD_REQUEST

    if 'category_id' in data:
        category_id = data['category_id']
        if not isinstance(category_id, int) or isinstance(category_id, bool) or category_id <= 0:
            return jsonify({'error': 'Invalid category_id'}), HTTPStatus.BAD_REQUEST
        if db.get_category(category_id) is None:
            return jsonify({'error': 'Category not found'}), HTTPStatus.BAD_REQUEST
    if 'name' in data:
        name = data['name']
        if not isinstance(name, str) or not name.strip():
            return jsonify({'error': 'Invalid name'}), HTTPStatus.BAD_REQUEST
        data['name'] = name.strip()
    if 'price' in data:
        price = data['price']
        if not isinstance(price, (float, int)) or isinstance(price, bool) or not isfinite(price) or price < 0:
            return jsonify({'error': 'Invalid price'}), HTTPStatus.BAD_REQUEST
    if 'stock' in data:
        stock = data['stock']
        if not isinstance(stock, int) or isinstance(stock, bool) or stock < 0:
            return jsonify({'error': 'Invalid stock'}), HTTPStatus.BAD_REQUEST
    if 'description' in data:
        description = data['description']
        if not isinstance(description, str):
            return jsonify({'error': 'Invalid description'}), HTTPStatus.BAD_REQUEST
        data['description'] = description.strip() or None

    try:
        if not db.update_product(product_id, **data):
            return jsonify({'error': 'Product not found'}), HTTPStatus.NOT_FOUND
        return '', HTTPStatus.NO_CONTENT
    except ValueError as error:
        return jsonify({'error': str(error)}), HTTPStatus.BAD_REQUEST

@api_bp.route('/products/<int:product_id>', methods=('DELETE',))
def delete_product(product_id):
    if product_id <= 0:
        return jsonify({'error': 'Invalid product_id'}), HTTPStatus.BAD_REQUEST
    if not db.delete_product(product_id):
        return jsonify({'error': 'Product not found'}), HTTPStatus.NOT_FOUND
    return '', HTTPStatus.NO_CONTENT
